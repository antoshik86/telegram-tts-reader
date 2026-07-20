import asyncio
import json
import os
import threading
from pathlib import Path
from dataclasses import dataclass

import edge_tts
import pygame
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox


@dataclass
class Message:
    chat_id: int
    user_id: int
    user_name: str
    text: str
    is_outgoing: bool


class TelegramTTSApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Telegram TTS Reader")
        self.root.geometry("750x650")
        self.root.minsize(650, 550)

        self.config = self._load_config()
        self._running = False
        self._chats = []
        self._selected_chats = set()

        pygame.mixer.init()
        self._setup_ui()

    def _load_config(self) -> dict:
        config_path = Path(__file__).parent / "config.json"
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {
            "api_id": 0,
            "api_hash": "",
            "database_directory": "tdlib_data",
            "database_encryption_key": "change_me",
            "voice_settings": {
                "default_voice": "ru-RU-DmitryNeural",
                "rate": "+0%",
                "volume": "+0%"
            },
            "user_voices": {},
            "chat_voices": {},
            "read_chats": []
        }

    def _save_config(self):
        config_path = Path(__file__).parent / "config.json"
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)

    def _setup_ui(self):
        style = ttk.Style()
        style.configure("Title.TLabel", font=("Segoe UI", 13, "bold"))
        style.configure("Status.TLabel", font=("Segoe UI", 9))
        style.configure("Chat.TCheckbutton", font=("Segoe UI", 9))

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        tab_main = ttk.Frame(notebook, padding=10)
        tab_chats = ttk.Frame(notebook, padding=10)
        tab_voices = ttk.Frame(notebook, padding=10)

        notebook.add(tab_main, text="  Главная  ")
        notebook.add(tab_chats, text="  Чаты  ")
        notebook.add(tab_voices, text="  Голоса  ")

        self._setup_main_tab(tab_main)
        self._setup_chats_tab(tab_chats)
        self._setup_voices_tab(tab_voices)

    def _setup_main_tab(self, parent):
        title = ttk.Label(parent, text="Telegram TTS Reader", style="Title.TLabel")
        title.pack(pady=(0, 10))

        settings_frame = ttk.LabelFrame(parent, text="Подключение", padding=8)
        settings_frame.pack(fill=tk.X, pady=(0, 8))

        row1 = ttk.Frame(settings_frame)
        row1.pack(fill=tk.X)
        ttk.Label(row1, text="API ID:").pack(side=tk.LEFT)
        self.api_id_entry = ttk.Entry(row1, width=15)
        self.api_id_entry.pack(side=tk.LEFT, padx=5)
        self.api_id_entry.insert(0, str(self.config.get("api_id", "")))

        ttk.Label(row1, text="API Hash:").pack(side=tk.LEFT, padx=(15, 0))
        self.api_hash_entry = ttk.Entry(row1, width=30)
        self.api_hash_entry.pack(side=tk.LEFT, padx=5)
        self.api_hash_entry.insert(0, self.config.get("api_hash", ""))

        ttk.Button(row1, text="Сохранить", command=self._save).pack(side=tk.LEFT)

        voice_frame = ttk.LabelFrame(parent, text="Голос", padding=8)
        voice_frame.pack(fill=tk.X, pady=(0, 8))

        row2 = ttk.Frame(voice_frame)
        row2.pack(fill=tk.X)

        ttk.Label(row2, text="Голос:").pack(side=tk.LEFT)
        self.voice_var = tk.StringVar(
            value=self.config.get("voice_settings", {}).get("default_voice", "")
        )
        self.voice_combo = ttk.Combobox(
            row2, textvariable=self.voice_var, width=25,
            values=["ru-RU-DmitryNeural", "ru-RU-SvetlanaNeural"]
        )
        self.voice_combo.pack(side=tk.LEFT, padx=5)

        ttk.Label(row2, text="Скорость:").pack(side=tk.LEFT, padx=(15, 0))
        self.rate_var = tk.StringVar(
            value=self.config.get("voice_settings", {}).get("rate", "+0%")
        )
        ttk.Combobox(
            row2, textvariable=self.rate_var, width=7,
            values=["-50%", "-25%", "+0%", "+25%", "+50%"]
        ).pack(side=tk.LEFT, padx=5)

        ttk.Label(row2, text="Громкость:").pack(side=tk.LEFT, padx=(15, 0))
        self.vol_var = tk.StringVar(
            value=self.config.get("voice_settings", {}).get("volume", "+0%")
        )
        ttk.Combobox(
            row2, textvariable=self.vol_var, width=7,
            values=["-50%", "-25%", "+0%", "+25%", "+50%"]
        ).pack(side=tk.LEFT, padx=5)

        control_frame = ttk.Frame(parent)
        control_frame.pack(fill=tk.X, pady=(0, 8))

        self.start_btn = ttk.Button(
            control_frame, text="▶  Старт", command=self._start
        )
        self.start_btn.pack(side=tk.LEFT)

        self.stop_btn = ttk.Button(
            control_frame, text="⏹  Стоп", command=self._stop, state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        self.status_label = ttk.Label(
            control_frame, text="Готов к работе", style="Status.TLabel"
        )
        self.status_label.pack(side=tk.LEFT, padx=(20, 0))

        log_frame = ttk.LabelFrame(parent, text="Лог", padding=5)
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.log_text = scrolledtext.ScrolledText(
            log_frame, height=10, font=("Consolas", 9), state=tk.DISABLED
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

        bottom = ttk.Frame(log_frame)
        bottom.pack(fill=tk.X, pady=(5, 0))
        ttk.Button(bottom, text="Очистить", command=self._clear_log).pack(
            side=tk.RIGHT
        )

    def _setup_chats_tab(self, parent):
        header = ttk.Frame(parent)
        header.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(
            header, text="Выберите чати для чтения:", font=("Segoe UI", 10, "bold")
        ).pack(side=tk.LEFT)

        ttk.Button(header, text="Обновить список", command=self._load_chats).pack(
            side=tk.RIGHT
        )

        self.chat_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            header, text="Все чаты", variable=self.chat_var,
            command=self._toggle_all_chats
        ).pack(side=tk.RIGHT, padx=10)

        list_frame = ttk.Frame(parent)
        list_frame.pack(fill=tk.BOTH, expand=True)

        self.chat_listbox = tk.Listbox(
            list_frame, selectmode=tk.MULTIPLE, font=("Segoe UI", 9)
        )
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL,
                                  command=self.chat_listbox.yview)
        self.chat_listbox.config(yscrollcommand=scrollbar.set)

        self.chat_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self._log_in_list("Нажмите 'Обновить список' после подключения")

    def _setup_voices_tab(self, parent):
        ttk.Label(
            parent, text="Настройка голосов для пользователей:",
            font=("Segoe UI", 10, "bold")
        ).pack(pady=(0, 10))

        info = ttk.Label(
            parent,
            text="Назначьте разные голоса для разных людей.\n"
                 "ID пользователя можно узнать через @userinfobot в Telegram.",
            font=("Segoe UI", 8), foreground="gray"
        )
        info.pack(pady=(0, 10))

        self.voice_mapping_frame = ttk.Frame(parent)
        self.voice_mapping_frame.pack(fill=tk.BOTH, expand=True)

        self.user_voice_entries = {}

        self._add_voice_row("По умолчанию", "default",
                            self.config.get("voice_settings", {}).get(
                                "default_voice", "ru-RU-DmitryNeural"
                            ))

        for uid, voice in self.config.get("user_voices", {}).items():
            self._add_voice_row(f"User {uid}", uid, voice)

        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(btn_frame, text="+ Добавить пользователя",
                   command=self._add_user_voice).pack(side=tk.LEFT)
        ttk.Button(btn_frame, text="Сохранить голоса",
                   command=self._save_voices).pack(side=tk.RIGHT)

    def _add_voice_row(self, label: str, user_id: str, voice: str):
        row = ttk.Frame(self.voice_mapping_frame)
        row.pack(fill=tk.X, pady=2)

        ttk.Label(row, text=f"{label}:", width=20, anchor=tk.W).pack(
            side=tk.LEFT
        )

        var = tk.StringVar(value=voice)
        combo = ttk.Combobox(
            row, textvariable=var, width=25,
            values=["ru-RU-DmitryNeural", "ru-RU-SvetlanaNeural"]
        )
        combo.pack(side=tk.LEFT, padx=5)

        self.user_voice_entries[user_id] = var

    def _add_user_voice(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить пользователя")
        dialog.geometry("300x120")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="ID пользователя:").pack(pady=5)
        entry = ttk.Entry(dialog, width=30)
        entry.pack(pady=5)

        def add():
            uid = entry.get().strip()
            if uid:
                self._add_voice_row(f"User {uid}", uid, "ru-RU-DmitryNeural")
                dialog.destroy()

        ttk.Button(dialog, text="Добавить", command=add).pack(pady=10)

    def _save_voices(self):
        user_voices = {}
        for uid, var in self.user_voice_entries.items():
            if uid != "default":
                user_voices[uid] = var.get()

        self.config["user_voices"] = user_voices
        self.config["voice_settings"]["default_voice"] = (
            self.user_voice_entries.get("default", tk.StringVar()).get()
        )
        self._save_config()
        messagebox.showinfo("Готово", "Голоса сохранены!")

    def _log(self, message: str):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _log_in_list(self, message: str):
        self.chat_listbox.insert(tk.END, message)

    def _clear_log(self):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _toggle_all_chats(self):
        if self.chat_var.get():
            self.chat_listbox.select_clear(0, tk.END)
        else:
            self.chat_listbox.select_set(0, tk.END)

    def _load_chats(self):
        self.chat_listbox.delete(0, tk.END)
        self._log_in_list("Загрузка чатов...")
        thread = threading.Thread(target=self._fetch_chats, daemon=True)
        thread.start()

    def _fetch_chats(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self._get_chats_async())
        except Exception as e:
            self.root.after(0, self._log_in_list, f"Ошибка: {e}")
        finally:
            loop.close()

    async def _get_chats_async(self):
        from aiotdlib import Client, ClientSettings

        client = Client(
            settings=ClientSettings(
                api_id=self.config["api_id"],
                api_hash=self.config["api_hash"],
                database_directory=self.config.get("database_directory", "tdlib_data"),
                database_encryption_key=self.config.get(
                    "database_encryption_key", "change_me"
                )
            )
        )

        async with client:
            chats = await client.api.get_chats()
            self._chats = []

            for chat_id in chats.chat_ids[:100]:
                try:
                    chat = await client.api.get_chat(chat_id)
                    title = chat.title if hasattr(chat, "title") and chat.title else ""

                    if not title:
                        if hasattr(chat, "type"):
                            chat_type = chat.type
                            if hasattr(chat_type, "user_id"):
                                user = await client.api.get_user(chat_type.user_id)
                                title = (
                                    f"{user.first_name} "
                                    f"{user.last_name or ''}"
                                ).strip()

                    if not title:
                        title = f"Chat {chat_id}"

                    self._chats.append((chat_id, title))
                except Exception:
                    self._chats.append((chat_id, f"Chat {chat_id}"))

            self.root.after(0, self._update_chat_list)

    def _update_chat_list(self):
        self.chat_listbox.delete(0, tk.END)
        for chat_id, title in self._chats:
            self.chat_listbox.insert(tk.END, f"{title} ({chat_id})")

    def _save(self):
        try:
            self.config["api_id"] = int(self.api_id_entry.get() or 0)
        except ValueError:
            self.config["api_id"] = 0
        self.config["api_hash"] = self.api_hash_entry.get()
        self.config["voice_settings"]["default_voice"] = self.voice_var.get()
        self.config["voice_settings"]["rate"] = self.rate_var.get()
        self.config["voice_settings"]["volume"] = self.vol_var.get()
        self._save_config()
        self._log("Настройки сохранены")

    def _start(self):
        api_id = self.api_id_entry.get()
        api_hash = self.api_hash_entry.get()

        if not api_id or not api_hash or api_id == "0":
            messagebox.showerror(
                "Ошибка",
                "Введите API ID и API Hash!\nПолучите на my.telegram.org"
            )
            return

        self._save()

        selected = self.chat_listbox.curselection()
        read_all = self.chat_var.get()

        self._running = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_label.config(text="Подключение...")

        self._log("Запуск...")

        thread = threading.Thread(
            target=self._run_async,
            args=(selected, read_all),
            daemon=True
        )
        thread.start()

    def _stop(self):
        self._running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.status_label.config(text="Остановлено")
        self._log("Остановлено")

    def _run_async(self, selected_indices, read_all):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(
                self._connect_and_read(selected_indices, read_all)
            )
        except Exception as e:
            self.root.after(0, self._log, f"Ошибка: {e}")
            self.root.after(0, self._set_status, "Ошибка")
        finally:
            loop.close()

    def _set_status(self, text: str):
        self.status_label.config(text=text)

    async def _connect_and_read(self, selected_indices, read_all):
        from aiotdlib import Client, ClientSettings

        client = Client(
            settings=ClientSettings(
                api_id=self.config["api_id"],
                api_hash=self.config["api_hash"],
                database_directory=self.config.get("database_directory", "tdlib_data"),
                database_encryption_key=self.config.get(
                    "database_encryption_key", "change_me"
                )
            )
        )

        async with client:
            self.root.after(0, self._log, "Подключено к Telegram!")
            self.root.after(0, self._set_status, "Подключено")

            me = await client.api.get_me()
            name = f"{me.first_name} {me.last_name or ''}".strip()
            self.root.after(0, self._log, f"Вы: {name}")

            chats = await client.api.get_chats()
            target_chats = []

            if read_all:
                target_chats = list(chats.chat_ids)
            else:
                for idx in selected_indices:
                    if idx < len(self._chats):
                        target_chats.append(self._chats[idx][0])

            self.root.after(
                0, self._log, f"Чатов для чтения: {len(target_chats)}"
            )

            total = 0

            for chat_id in target_chats:
                if not self._running:
                    break

                try:
                    chat = await client.api.get_chat(chat_id)
                    unread = chat.unread_count

                    if unread == 0:
                        continue

                    title = (
                        chat.title
                        if hasattr(chat, "title") and chat.title
                        else f"Chat {chat_id}"
                    )

                    self.root.after(
                        0, self._log, f"\n--- {title} ({unread} непрочитанных) ---"
                    )

                    history = await client.api.get_chat_history(
                        chat_id, limit=unread
                    )

                    for msg in reversed(history.messages):
                        if not self._running:
                            break

                        if msg and hasattr(msg, "content"):
                            content = msg.content
                            if hasattr(content, "text"):
                                text = content.text.text
                            else:
                                continue

                            sender = msg.sender_id
                            user_id = (
                                sender.user_id
                                if hasattr(sender, "user_id")
                                else 0
                            )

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

                            short = text[:60] + "..." if len(text) > 60 else text
                            self.root.after(
                                0, self._log, f"  [{user_name}]: {short}"
                            )

                            await self._speak(text, user_name, user_id)
                            total += 1

                except Exception as e:
                    self.root.after(0, self._log, f"Ошибка: {e}")

            self.root.after(0, self._log, f"\nВсего прочитано: {total}")
            self.root.after(0, self._set_status, "Завершено")

    async def _speak(self, text: str, user_name: str, user_id: int):
        user_voices = self.config.get("user_voices", {})
        voice = user_voices.get(
            str(user_id),
            self.config["voice_settings"]["default_voice"]
        )

        full_text = f"{user_name} говорит: {text}"
        output_file = f"temp_{hash(text) % 100000}.mp3"

        try:
            communicate = edge_tts.Communicate(
                full_text, voice,
                rate=self.config["voice_settings"]["rate"],
                volume=self.config["voice_settings"]["volume"]
            )
            await communicate.save(output_file)

            pygame.mixer.music.load(output_file)
            pygame.mixer.music.play()

            while pygame.mixer.music.get_busy() and self._running:
                await asyncio.sleep(0.1)

            pygame.mixer.music.unload()

            if os.path.exists(output_file):
                os.remove(output_file)

        except Exception as e:
            self.root.after(0, self._log, f"TTS: {e}")

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        self._running = False
        pygame.mixer.quit()
        self.root.destroy()


if __name__ == "__main__":
    app = TelegramTTSApp()
    app.run()
