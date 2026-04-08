import asyncio
import csv
import json
import logging
import os
import random
import time
from typing import Dict, List, Optional

from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.errors import FloodWaitError, RPCError
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import User
from tqdm import tqdm

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('parser.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class TelegramBioParser:
    def __init__(self):
        self.api_id = os.getenv('API_ID')
        self.api_hash = os.getenv('API_HASH')
        self.phone_number = os.getenv('PHONE_NUMBER')
        self.session_name = os.getenv('SESSION_NAME', 'telegram_session')
        
        if not self.api_id or not self.api_hash:
            raise ValueError("Необходимо указать API_ID и API_HASH в .env файле")
        
        self.client = TelegramClient(self.session_name, self.api_id, self.api_hash)
        
        # Ключевые слова для поиска в bio
        self.keywords = [
            'twitter', 'x.com', 'linktr.ee', 'linktree',
            'instagram', 'youtube', 'tiktok', 'facebook', 'github'
        ]
    
    async def connect(self):
        """Подключение к Telegram и авторизация"""
        await self.client.start(phone=self.phone_number)
        logger.info("Успешно подключен к Telegram")
    
    def extract_keywords_from_bio(self, bio: str) -> List[str]:
        """Извлечение ключевых слов из биографии пользователя"""
        if not bio:
            return []
        
        bio_lower = bio.lower()
        found_keywords = []
        
        for keyword in self.keywords:
            if keyword.lower() in bio_lower:
                found_keywords.append(keyword)
        
        return found_keywords
    
    async def get_user_info(self, user_id: int) -> Optional[Dict]:
        """Получение информации о пользователе по ID"""
        try:
            # Используем GetFullUserRequest для получения полной информации, включая bio
            full_user = await self.client(GetFullUserRequest(id=user_id))
            user = full_user.users[0]
            user_full = full_user.full_user
            
            # Извлекаем bio из объекта профиля
            bio = getattr(user_full, 'about', None)
            
            # Извлекаем найденные ключевые слова
            found_keywords = self.extract_keywords_from_bio(bio)
            
            # Если нет ключевых слов, возвращаем None
            if not found_keywords:
                return None
            
            return {
                'user_id': user.id,
                'username': getattr(user, 'username', '') or '',
                'first_name': getattr(user, 'first_name', '') or '',
                'last_name': getattr(user, 'last_name', '') or '',
                'bio': bio or '',
                'found_keywords': ', '.join(found_keywords)
            }
        
        except FloodWaitError as e:
            logger.warning(f"FloodWaitError: ждем {e.seconds} секунд перед повторной попыткой")
            await asyncio.sleep(e.seconds)
            # Повторная попытка
            return await self.get_user_info(user_id)
        
        except RPCError as e:
            logger.error(f"Ошибка при получении информации о пользователе {user_id}: {e}")
            return None
        
        except Exception as e:
            logger.error(f"Неизвестная ошибка при получении информации о пользователе {user_id}: {e}")
            return None
    
    async def parse_users(self, input_file: str, output_file_csv: str, output_file_json: str = None):
        """Основной метод для парсинга пользователей"""
        # Чтение ID пользователей из файла
        with open(input_file, 'r', encoding='utf-8') as f:
            user_ids = []
            for line in f:
                line = line.strip()
                if line:
                    try:
                        user_id = int(line)
                        user_ids.append(user_id)
                    except ValueError:
                        logger.warning(f"Неверный формат ID в строке: {line}")
        
        logger.info(f"Загружено {len(user_ids)} пользовательских ID для обработки")
        
        # Список для хранения отфильтрованных пользователей
        filtered_users = []
        
        # Обработка пользователей с прогресс-баром
        for user_id in tqdm(user_ids, desc="Обработка пользователей", unit="user"):
            user_info = await self.get_user_info(user_id)
            
            if user_info:
                filtered_users.append(user_info)
                logger.info(f"Найден пользователь с ключевыми словами: {user_info['username'] or user_info['first_name']} (ID: {user_id})")
            
            # Задержка между запросами для избежания банов
            await asyncio.sleep(random.uniform(1, 2))
        
        logger.info(f"Обработано {len(user_ids)} пользователей, найдено {len(filtered_users)} подходящих")
        
        # Сохранение результатов в CSV
        if filtered_users:
            with open(output_file_csv, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['user_id', 'username', 'first_name', 'last_name', 'bio', 'found_keywords']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                writer.writeheader()
                for user in filtered_users:
                    writer.writerow(user)
            
            logger.info(f"Результаты сохранены в {output_file_csv}")
            
            # Сохранение результатов в JSON (опционально)
            if output_file_json:
                with open(output_file_json, 'w', encoding='utf-8') as jsonfile:
                    json.dump(filtered_users, jsonfile, ensure_ascii=False, indent=2)
                
                logger.info(f"Результаты также сохранены в {output_file_json}")
        else:
            logger.info("Не найдено ни одного пользователя, соответствующего критериям")
    
    async def close(self):
        """Закрытие клиента"""
        if self.client.is_connected():
            await self.client.disconnect()


async def main():
    parser = TelegramBioParser()
    
    try:
        await parser.connect()
        await parser.parse_users(
            input_file='user_ids.txt',
            output_file_csv='filtered_users.csv',
            output_file_json='filtered_users.json'
        )
    except KeyboardInterrupt:
        logger.info("Операция прервана пользователем")
    except Exception as e:
        logger.error(f"Произошла ошибка: {e}")
    finally:
        await parser.close()


if __name__ == "__main__":
    asyncio.run(main())