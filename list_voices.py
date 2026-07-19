import asyncio
import json

import edge_tts


async def list_voices(language_filter: str = "ru"):
    voices = await edge_tts.list_voices()

    if language_filter:
        voices = [v for v in voices if v["Locale"].startswith(language_filter)]

    print(f"\nДоступные голоса ({language_filter.upper()}):\n")
    print(f"{'Имя':<30} {'Пол':<10} {'Локаль':<10}")
    print("-" * 50)

    for voice in voices:
        print(f"{voice['ShortName']:<30} {voice['Gender']:<10} {voice['Locale']:<10}")

    return voices


async def list_all_voices():
    voices = await edge_tts.list_voices()

    print("\nВсе доступные голоса:\n")
    print(f"{'Имя':<40} {'Пол':<10} {'Локаль':<10}")
    print("-" * 60)

    for voice in voices:
        print(f"{voice['ShortName']:<40} {voice['Gender']:<10} {voice['Locale']:<10}")

    return voices


async def test_voice(voice_name: str, text: str = "Привет, это тест голоса"):
    print(f"\nТест голоса: {voice_name}")
    print(f"Текст: {text}")

    communicate = edge_tts.Communicate(text, voice_name)
    await communicate.save("test_voice.mp3")

    print("Аудио сохранено: test_voice.mp3")
    print("Для воспроизведения откройте файл в плеере")


async def main():
    print("Voice List Helper")
    print("=================\n")

    print("1. Показать русские голоса")
    print("2. Показать все голоса")
    print("3. Тестировать голос")
    print("4. Экспорт в конфиг\n")

    choice = input("Выберите действие (1-4): ")

    if choice == "1":
        await list_voices("ru")
    elif choice == "2":
        await list_all_voices()
    elif choice == "3":
        voice = input("Введите имя голоса (например, ru-RU-DmitryNeural): ")
        text = input("Введите текст для теста (или Enter для стандартного): ")
        if not text:
            text = "Привет, это тест голоса"
        await test_voice(voice, text)
    elif choice == "4":
        voices = await list_voices("ru")
        config = {
            "available_voices": [
                {"name": v["ShortName"], "gender": v["Gender"]}
                for v in voices
            ]
        }
        with open("voices.json", "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        print("Голоса сохранены в voices.json")


if __name__ == "__main__":
    asyncio.run(main())
