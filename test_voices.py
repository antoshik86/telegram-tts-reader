import asyncio
import edge_tts

async def main():
    voices = await edge_tts.list_voices()
    ru_voices = [v for v in voices if v["Locale"].startswith("ru")]

    print("Русские голоса:\n")
    for v in ru_voices:
        print(f"  {v['ShortName']:<30} {v['Gender']}")

    print("\nТест голоса: ru-RU-DmitryNeural")
    communicate = edge_tts.Communicate("Привет! Я читаю твои сообщения.", "ru-RU-DmitryNeural")
    await communicate.save("test.mp3")
    print("Сохранено: test.mp3")

asyncio.run(main())
