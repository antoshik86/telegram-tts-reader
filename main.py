import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Dict, Optional, List
from dataclasses import dataclass
from enum import Enum

import edge_tts
import pygame


class TTSState(Enum):
    IDLE = "idle"
    PLAYING = "playing"
    PAUSED = "paused"


@dataclass
class Message:
    chat_id: int
    user_id: int
    user_name: str
    text: str
    is_outgoing: bool
    timestamp: int


class TelegramTTSReader:
    def __init__(self, config_path: str = "config.json"):
        self.config = self._load_config(config_path)
        self.client = None
        self.tts_state = TTSState.IDLE
        self.message_queue: asyncio.Queue = asyncio.Queue()
        self.user_voices: Dict[int, str] = {}
        self.chat_voices: Dict[int, str] = {}
        self._running = False

        pygame.mixer.init()

        self._parse_voice_settings()

    def _load_config(self, config_path: str) -> dict:
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _parse_voice_settings(self):
        for user_id_str, voice in self.config.get("user_voices", {}).items():
            try:
                self.user_voices[int(user_id_str)] = voice
            except ValueError:
                pass

        for chat_id_str, voice in self.config.get("chat_voices", {}).items():
            try:
                self.chat_voices[int(chat_id_str)] = voice
            except ValueError:
                pass

    def get_voice_for_user(self, user_id: int, chat_id: int) -> str:
        if user_id in self.user_voices:
            return self.user_voices[user_id]
        if chat_id in self.chat_voices:
            return self.chat_voices[chat_id]
        return self.config["voice_settings"]["default_voice"]

    async def text_to_speech(self, text: str, voice: str) -> Optional[str]:
        output_file = f"temp_audio_{hash(text) % 100000}.mp3"

        try:
            communicate = edge_tts.Communicate(
                text,
                voice,
                rate=self.config["voice_settings"]["rate"],
                volume=self.config["voice_settings"]["volume"]
            )
            await communicate.save(output_file)
            return output_file
        except Exception as e:
            print(f"TTS error: {e}")
            return None

    def play_audio(self, file_path: str):
        try:
            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()
            self.tts_state = TTSState.PLAYING

            while pygame.mixer.music.get_busy():
                pygame.time.wait(100)

            self.tts_state = TTSState.IDLE
        except Exception as e:
            print(f"Playback error: {e}")
        finally:
            if os.path.exists(file_path):
                os.remove(file_path)

    async def speak_message(self, message: Message):
        if message.is_outgoing and self.config.get("ignore_outgoing", True):
            return

        voice = self.get_voice_for_user(message.user_id, message.chat_id)
        text = f"{message.user_name} говорит: {message.text}"

        print(f"[{message.user_name}]: {message.text}")
        print(f"Voice: {voice}")

        audio_file = await self.text_to_speech(text, voice)
        if audio_file:
            self.play_audio(audio_file)

    async def process_queue(self):
        while self._running:
            try:
                message = await asyncio.wait_for(
                    self.message_queue.get(),
                    timeout=1.0
                )
                await self.speak_message(message)
                self.message_queue.task_done()
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                print(f"Queue processing error: {e}")

    async def get_unread_messages(self, client) -> List[Message]:
        messages = []
        try:
            chats = await client.api.get_chats()
            for chat_id in chats.chat_ids:
                chat = await client.api.get_chat(chat_id)
                if chat.unread_count > 0:
                    history = await client.api.get_chat_history(
                        chat_id,
                        limit=min(
                            chat.unread_count,
                            self.config.get("max_messages_per_chat", 50)
                        )
                    )
                    for msg in reversed(history.messages):
                        if msg and hasattr(msg, "content"):
                            content = msg.content
                            if hasattr(content, "text"):
                                text = content.text.text
                            else:
                                continue

                            sender = msg.sender_id
                            if hasattr(sender, "user_id"):
                                user_id = sender.user_id
                            else:
                                user_id = 0

                            user_name = "Unknown"
                            try:
                                if user_id:
                                    user = await client.api.get_user(user_id)
                                    user_name = (
                                        f"{user.first_name} "
                                        f"{user.last_name or ''}"
                                    ).strip()
                            except Exception:
                                user_name = f"User {user_id}"

                            messages.append(Message(
                                chat_id=chat_id,
                                user_id=user_id,
                                user_name=user_name,
                                text=text,
                                is_outgoing=msg.is_outgoing,
                                timestamp=msg.date
                            ))
        except Exception as e:
            print(f"Error getting unread messages: {e}")

        return messages

    async def start(self):
        from aiotdlib import Client, ClientSettings

        self._running = True

        client = Client(
            settings=ClientSettings(
                api_id=self.config["api_id"],
                api_hash=self.config["api_hash"],
                database_directory=self.config.get(
                    "database_directory", "tdlib_data"
                ),
                database_encryption_key=self.config.get(
                    "database_encryption_key", "change_me"
                )
            )
        )

        async with client:
            print("Connected to Telegram!")

            messages = await self.get_unread_messages(client)
            print(f"Found {len(messages)} unread messages")

            for msg in messages:
                await self.message_queue.put(msg)

            queue_processor = asyncio.create_task(self.process_queue())

            client.add_update_handler(
                "updateNewMessage",
                self._on_new_message
            )

            try:
                await asyncio.Event().wait()
            except KeyboardInterrupt:
                pass
            finally:
                self._running = False
                queue_processor.cancel()

    async def _on_new_message(self, update):
        if "message" not in update:
            return

        msg = update["message"]
        if msg.get("is_outgoing", False):
            return

        content = msg.get("content", {})
        if "text" not in content:
            return

        text = content["text"].get("text", "")
        if not text:
            return

        sender = msg.get("sender_id", {})
        user_id = sender.get("user_id", 0)

        user_name = "Unknown"
        try:
            if user_id:
                user = await self.client.api.get_user(user_id)
                user_name = (
                    f"{user.first_name} "
                    f"{user.last_name or ''}"
                ).strip()
        except Exception:
            user_name = f"User {user_id}"

        message = Message(
            chat_id=msg.get("chat_id", 0),
            user_id=user_id,
            user_name=user_name,
            text=text,
            is_outgoing=False,
            timestamp=msg.get("date", 0)
        )

        await self.message_queue.put(message)


async def main():
    print("Telegram TTS Reader")
    print("===================")
    print("Press Ctrl+C to stop\n")

    reader = TelegramTTSReader()
    await reader.start()


if __name__ == "__main__":
    asyncio.run(main())
