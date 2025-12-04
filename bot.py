import discord
from discord.ext import commands
from discord import app_commands
from discord.ui import View, Modal, TextInput
import json
import os
from datetime import datetime
import re

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

config = {}
if os.path.exists("config.json"):
    with open("config.json", "r", encoding="utf-8") as f:
        config = json.load(f)

APPLICATION_CHANNEL_ID = config.get("review_channel_id")
MODERATOR_ROLE_ID = config.get("moderator_role_id")
WELCOME_CHANNEL_ID = config.get("welcome_channel_id")
FORM_MESSAGE_ID = config.get("form_message_id")

birthdays_data = {}
if os.path.exists("birthdays.json"):
    with open("birthdays.json", "r", encoding="utf-8") as f:
        birthdays_data = json.load(f)

applications_data = {}

class FirstPartForm(Modal, title="Игровая информация"):
    nickname = TextInput(
        label="Игровой Nickname:",
        placeholder="Введите ваш игровой никнейм...",
        required=True,
        max_length=100
    )
    
    passport = TextInput(
        label="Номер Паспорта:",
        placeholder="Например: AB123456",
        required=True,
        max_length=50
    )
    
    experience = TextInput(
        label="Опыт:",
        placeholder="Опишите ваш опыт в GTA RP...",
        required=True,
        style=discord.TextStyle.paragraph,
        max_length=500
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        user_id = interaction.user.id
        applications_data[user_id] = {
            "nickname": self.nickname.value,
            "passport": self.passport.value,
            "experience": self.experience.value
        }
        
        embed = discord.Embed(
            title="✅ Первая часть заполнена!",
            description="Нажмите на кнопку ниже, чтобы продолжить заполнение анкеты ООС информации.",
            color=discord.Color.green()
        )
        
        second_view = SecondPartView()
        await interaction.response.send_message(embed=embed, view=second_view, ephemeral=True)

class SecondPartForm(Modal, title="ООС Информация"):
    name = TextInput(
        label="Имя:",
        placeholder="Ваше реальное имя...",
        required=True,
        max_length=100
    )
    
    playtime = TextInput(
        label="Время в игре:",
        placeholder="Например: 2-4 часа в день",
        required=True,
        max_length=100
    )
    
    timezone = TextInput(
        label="Часовой пояс:",
        placeholder="Например: UTC+3",
        required=True,
        max_length=50
    )
    
    birth_date = TextInput(
        label="Дата рождения:",
        placeholder="день.месяц.год (например: 15.05.1990)",
        required=True,
        max_length=50
    )
    
    about = TextInput(
        label="О себе:",
        placeholder="Расскажите о себе...",
        required=True,
        style=discord.TextStyle.paragraph,
        max_length=1000
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        user_id = interaction.user.id
        
        if user_id not in applications_data:
            await interaction.response.send_message(
                "❌ Ошибка: сначала заполните первую часть анкеты!",
                ephemeral=True
            )
            return
        
        applications_data[user_id].update({
            "name": self.name.value,
            "playtime": self.playtime.value,
            "timezone": self.timezone.value,
            "birth_date": self.birth_date.value,
            "about": self.about.value
        })
        
        if APPLICATION_CHANNEL_ID:
            channel = bot.get_channel(APPLICATION_CHANNEL_ID)
            if channel:
                embed = discord.Embed(
                    title="📋 Новая анкета на рассмотрении",
                    color=discord.Color.blue(),
                    timestamp=datetime.now()
                )
                
                embed.add_field(name="Игровой Nickname", value=applications_data[user_id]["nickname"], inline=True)
                embed.add_field(name="Номер Паспорта", value=applications_data[user_id]["passport"], inline=True)
                embed.add_field(name="Опыт", value=applications_data[user_id]["experience"], inline=False)
                
                embed.add_field(name="Имя", value=applications_data[user_id]["name"], inline=True)
                embed.add_field(name="Время в игре", value=applications_data[user_id]["playtime"], inline=True)
                embed.add_field(name="Часовой пояс", value=applications_data[user_id]["timezone"], inline=True)
                embed.add_field(name="Дата рождения", value=applications_data[user_id]["birth_date"], inline=True)
                embed.add_field(name="О себе", value=applications_data[user_id]["about"], inline=False)
                
                embed.set_footer(text=f"ID пользователя: {user_id}")
                embed.set_author(name=str(interaction.user), icon_url=interaction.user.display_avatar.url)
                
                view = ReviewView(user_id)
                
                moderator_role = interaction.guild.get_role(MODERATOR_ROLE_ID) if MODERATOR_ROLE_ID else None
                if moderator_role:
                    await channel.send(f"{moderator_role.mention} Новая анкета на проверку!", embed=embed, view=view)
                else:
                    await channel.send(embed=embed, view=view)
        
        await interaction.response.send_message(
            "✅ Анкета успешно отправлена на рассмотрение! Ожидайте ответа в личных сообщениях.",
            ephemeral=True
        )
        
        del applications_data[user_id]

class StartView(View):
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="Заполнить форму", style=discord.ButtonStyle.primary, custom_id="start_application")
    async def start_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = FirstPartForm()
        await interaction.response.send_modal(modal)

class SecondPartView(View):
    def __init__(self):
        super().__init__(timeout=300)
    
    @discord.ui.button(label="📝 Продолжить заполнение", style=discord.ButtonStyle.success)
    async def continue_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = SecondPartForm()
        await interaction.response.send_modal(modal)

class ReviewView(View):
    def __init__(self, user_id):
        super().__init__(timeout=None)
        self.user_id = user_id
    
    @discord.ui.button(label="✅ Принять", style=discord.ButtonStyle.success, custom_id="accept_application")
    async def accept_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if MODERATOR_ROLE_ID and MODERATOR_ROLE_ID not in [role.id for role in interaction.user.roles]:
            await interaction.response.send_message("❌ У вас нет прав для принятия анкет!", ephemeral=True)
            return
        
        user = await bot.fetch_user(self.user_id)
        if user:
            try:
                embed = discord.Embed(
                    title="✅ Анкета принята!",
                    description=f"Поздравляем! Ваша анкета на сервере **Prostovski** была одобрена модератором {interaction.user.mention}.",
                    color=discord.Color.green(),
                    timestamp=datetime.now()
                )
                embed.set_footer(text="Добро пожаловать в нашу семью!")
                await user.send(embed=embed)
            except:
                pass
        
        for item in self.children:
            item.disabled = True
        
        embed = interaction.message.embeds[0]
        embed.color = discord.Color.green()
        embed.add_field(name="Статус", value=f"✅ Принято модератором {interaction.user.mention}", inline=False)
        
        await interaction.response.edit_message(embed=embed, view=self)
    
    @discord.ui.button(label="❌ Отклонить", style=discord.ButtonStyle.danger, custom_id="reject_application")
    async def reject_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if MODERATOR_ROLE_ID and MODERATOR_ROLE_ID not in [role.id for role in interaction.user.roles]:
            await interaction.response.send_message("❌ У вас нет прав для отклонения анкет!", ephemeral=True)
            return
        
        user = await bot.fetch_user(self.user_id)
        if user:
            try:
                embed = discord.Embed(
                    title="❌ Анкета отклонена",
                    description=f"К сожалению, ваша анкета на сервере **Prostovski** была отклонена модератором {interaction.user.mention}.",
                    color=discord.Color.red(),
                    timestamp=datetime.now()
                )
                embed.set_footer(text="Вы можете подать анкету повторно")
                await user.send(embed=embed)
            except:
                pass
        
        for item in self.children:
            item.disabled = True
        
        embed = interaction.message.embeds[0]
        embed.color = discord.Color.red()
        embed.add_field(name="Статус", value=f"❌ Отклонено модератором {interaction.user.mention}", inline=False)
        
        await interaction.response.edit_message(embed=embed, view=self)

@bot.event
async def on_ready():
    print(f"Бот {bot.user} успешно запущен!")
    
    bot.add_view(StartView())
    bot.add_view(ReviewView(user_id=0))
    
    if FORM_MESSAGE_ID and APPLICATION_CHANNEL_ID:
        try:
            channel = bot.get_channel(APPLICATION_CHANNEL_ID)
            if channel:
                try:
                    message = await channel.fetch_message(FORM_MESSAGE_ID)
                    await message.edit(view=StartView())
                    print(f"Панель с формой восстановлена в канале {channel.name}")
                except discord.NotFound:
                    print("Сообщение с формой не найдено")
        except Exception as e:
            print(f"Ошибка восстановления панели: {e}")
    
    try:
        guild = discord.utils.get(bot.guilds)
        if guild:
            bot.tree.copy_global_to(guild=guild)
            synced = await bot.tree.sync(guild=guild)
            print(f"Синхронизировано {len(synced)} команд")
    except Exception as e:
        print(f"Ошибка синхронизации команд: {e}")

@bot.event
async def on_member_join(member):
    if WELCOME_CHANNEL_ID:
        channel = bot.get_channel(WELCOME_CHANNEL_ID)
        if channel:
            embed = discord.Embed(
                title=f"Приветствуем тебя, {member.name}!",
                description=(
                    "**Чтобы вступить в нашу семью**\n"
                    "Подавай заявку в канале: https://discord.com/channels/1291712035817652307/1427231298665054228\n"
                    "Ознакомься с правилами,и каналами\n\n"
                    "**Чувствуй себя как дома**\n\n"
                    "*Мы рады видеть тебя в наших рядах!*"
                ),
                color=discord.Color.blue()
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            embed.set_image(url="https://i.imgur.com/YOUR_WELCOME_IMAGE.png")
            
            await channel.send(f"{member.mention}", embed=embed)

@bot.tree.command(name="setup", description="Настройка бота (только для администраторов)")
@app_commands.describe(
    channel="Канал для отправки анкет на проверку",
    role="Роль модераторов, которые могут проверять анкеты",
    welcome_channel="Канал для приветственных сообщений (опционально)"
)
async def setup(
    interaction: discord.Interaction,
    channel: discord.TextChannel,
    role: discord.Role,
    welcome_channel: discord.TextChannel = None
):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ У вас нет прав для использования этой команды!", ephemeral=True)
        return
    
    global APPLICATION_CHANNEL_ID, MODERATOR_ROLE_ID, WELCOME_CHANNEL_ID
    APPLICATION_CHANNEL_ID = channel.id
    MODERATOR_ROLE_ID = role.id
    
    response_text = (
        f"✅ Настройка завершена!\n"
        f"📋 Канал для анкет: {channel.mention}\n"
        f"👮 Роль модераторов: {role.mention}"
    )
    
    if welcome_channel:
        WELCOME_CHANNEL_ID = welcome_channel.id
        response_text += f"\n👋 Канал приветствий: {welcome_channel.mention}"
    
    config.update({
        "review_channel_id": APPLICATION_CHANNEL_ID,
        "moderator_role_id": MODERATOR_ROLE_ID,
        "welcome_channel_id": WELCOME_CHANNEL_ID
    })
    
    with open("config.json", "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=4)
    
    await interaction.response.send_message(response_text, ephemeral=True)

@bot.tree.command(name="post_form", description="Отправить форму для заполнения анкеты")
async def post_form(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ У вас нет прав для использования этой команды!", ephemeral=True)
        return
    
    embed = discord.Embed(
        title="Форма для вступления",
        description="Нажмите на кнопку ниже, чтобы заполнить форму.",
        color=discord.Color.blue()
    )
    embed.set_image(url="https://i.imgur.com/RrF2GoB.gif")
    
    view = StartView()
    message = await interaction.channel.send(embed=embed, view=view)
    
    global FORM_MESSAGE_ID
    FORM_MESSAGE_ID = message.id
    
    config["form_message_id"] = FORM_MESSAGE_ID
    
    with open("config.json", "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=4)
    
    await interaction.response.send_message("✅ Форма отправлена!", ephemeral=True)

@bot.tree.command(name="set_birthday", description="Установить дату рождения")
@app_commands.describe(date="Дата рождения в формате дд.мм.гг или дд.мм.гггг")
async def set_birthday(interaction: discord.Interaction, date: str):
    pattern = r'^(\d{1,2})\.(\d{1,2})\.(\d{2,4})$'
    match = re.match(pattern, date)
    
    if not match:
        await interaction.response.send_message(
            "❌ Неверный формат даты! Используйте формат: дд.мм.гг или дд.мм.гггг\nПример: 15.05.1990 или 15.05.90",
            ephemeral=True
        )
        return
    
    day, month, year = match.groups()
    day = int(day)
    month = int(month)
    year = int(year)
    
    if year < 100:
        year += 2000 if year < 50 else 1900
    
    if month < 1 or month > 12:
        await interaction.response.send_message(
            "❌ Неверный месяц! Месяц должен быть от 1 до 12",
            ephemeral=True
        )
        return
    
    if day < 1 or day > 31:
        await interaction.response.send_message(
            "❌ Неверный день! День должен быть от 1 до 31",
            ephemeral=True
        )
        return
    
    try:
        datetime(year, month, day)
    except ValueError:
        await interaction.response.send_message(
            "❌ Такой даты не существует! Проверьте правильность введенной даты",
            ephemeral=True
        )
        return
    
    user_id = str(interaction.user.id)
    birthdays_data[user_id] = {
        "day": day,
        "month": month,
        "year": year
    }
    
    with open("birthdays.json", "w", encoding="utf-8") as f:
        json.dump(birthdays_data, f, ensure_ascii=False, indent=4)
    
    formatted_date = f"{day:02d}.{month:02d}.{year}"
    await interaction.response.send_message(
        f"✅ Ваша дата рождения успешно установлена: **{formatted_date}**",
        ephemeral=True
    )

@bot.tree.command(name="birthday", description="Посмотреть дату рождения пользователя")
@app_commands.describe(user="Пользователь (оставьте пустым чтобы посмотреть свою дату)")
async def birthday(interaction: discord.Interaction, user: discord.Member = None):
    target_user = user if user else interaction.user
    user_id = str(target_user.id)
    
    if user_id not in birthdays_data:
        if target_user == interaction.user:
            await interaction.response.send_message(
                "❌ Вы еще не установили дату рождения. Используйте `/set_birthday дд.мм.гггг`",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                f"❌ У {target_user.mention} не установлена дата рождения",
                ephemeral=True
            )
        return
    
    bd = birthdays_data[user_id]
    formatted_date = f"{bd['day']:02d}.{bd['month']:02d}.{bd['year']}"
    
    today = datetime.now()
    age = today.year - bd['year']
    if (today.month, today.day) < (bd['month'], bd['day']):
        age -= 1
    
    if target_user == interaction.user:
        message = f"🎂 Ваша дата рождения: **{formatted_date}**\nВозраст: **{age} лет**"
    else:
        message = f"🎂 Дата рождения {target_user.mention}: **{formatted_date}**\nВозраст: **{age} лет**"
    
    await interaction.response.send_message(message, ephemeral=True)

@bot.tree.command(name="warn", description="Выдать предупреждение участнику")
@app_commands.describe(
    member="Участник, которому выдается предупреждение",
    reason="Причина предупреждения",
    hours="Время действия предупреждения в часах"
)
async def warn(interaction: discord.Interaction, member: discord.Member, reason: str, hours: int):
    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ У вас нет прав для выдачи предупреждений!", ephemeral=True)
        return
    
    if hours < 1:
        await interaction.response.send_message("❌ Время должно быть не менее 1 часа!", ephemeral=True)
        return
    
    warn_embed = discord.Embed(
        title="⚠️ Предупреждение",
        description=f"Вы получили предупреждение на сервере **{interaction.guild.name}**",
        color=discord.Color.orange(),
        timestamp=datetime.now()
    )
    warn_embed.add_field(name="Причина", value=reason, inline=False)
    warn_embed.add_field(name="Модератор", value=interaction.user.mention, inline=True)
    warn_embed.add_field(name="Время действия", value=f"{hours} час(ов)", inline=True)
    warn_embed.set_footer(text="Соблюдайте правила сервера")
    
    try:
        await member.send(embed=warn_embed)
        dm_status = "Успешно"
    except:
        dm_status = "⚠️ Не удалось отправить ЛС (закрыты личные сообщения)"
    
    channel_embed = discord.Embed(
        title="⚠️ Выдано предупреждение",
        color=discord.Color.orange(),
        timestamp=datetime.now()
    )
    channel_embed.add_field(name="Участник", value=member.mention, inline=True)
    channel_embed.add_field(name="Модератор", value=interaction.user.mention, inline=True)
    channel_embed.add_field(name="Причина", value=reason, inline=False)
    channel_embed.add_field(name="Время действия", value=f"{hours} час(ов)", inline=True)
    
    await interaction.response.send_message(embed=channel_embed)
    await interaction.followup.send(dm_status, ephemeral=True)

@bot.tree.command(name="рассылка", description="Отправить сообщение всем участникам с указанной ролью")
@app_commands.describe(
    text="Текст для рассылки (используйте \\n для переноса строки)",
    role="Роль, участникам которой будет отправлено сообщение"
)
async def broadcast(interaction: discord.Interaction, text: str, role: discord.Role):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ У вас нет прав для использования этой команды!", ephemeral=True)
        return
    
    formatted_text = text.replace("\\n", "\n")
    
    members_with_role = [member for member in interaction.guild.members if role in member.roles and not member.bot]
    
    if not members_with_role:
        await interaction.response.send_message(f"❌ Нет участников с ролью {role.mention}", ephemeral=True)
        return
    
    await interaction.response.send_message(
        f"📨 Начинаю рассылку для роли {role.mention}...\nВсего участников: {len(members_with_role)}",
        ephemeral=True
    )
    
    success_count = 0
    fail_count = 0
    
    for member in members_with_role:
        try:
            embed = discord.Embed(
                title=f"📢 Рассылка от {interaction.guild.name}",
                description=formatted_text,
                color=discord.Color.blue(),
                timestamp=datetime.now()
            )
            embed.set_footer(text=f"Отправлено администрацией сервера")
            await member.send(embed=embed)
            success_count += 1
        except:
            fail_count += 1
    
    result_message = (
        f"✅ Рассылка завершена!\n"
        f"Успешно отправлено: {success_count}\n"
        f"Не удалось отправить: {fail_count}"
    )
    await interaction.followup.send(result_message, ephemeral=True)

@bot.command(name="sync")
@commands.has_permissions(administrator=True)
async def sync(ctx):
    try:
        guild = ctx.guild
        bot.tree.copy_global_to(guild=guild)
        synced = await bot.tree.sync(guild=guild)
        await ctx.send(f"✅ Синхронизировано {len(synced)} slash-команд!")
    except Exception as e:
        await ctx.send(f"❌ Ошибка синхронизации: {e}")

@bot.command(name="help")
async def help_command(ctx):
    embed = discord.Embed(
        title="Помощь по командам бота",
        description="Список доступных команд для управления ботом анкет",
        color=discord.Color.blue()
    )
    
    embed.add_field(
        name="Slash-команды (используйте `/`)",
        value=(
            "`/setup` - Настройка бота (канал анкет, роль модераторов, канал приветствий)\n"
            "`/post_form` - Отправить панель с формой для заполнения\n"
            "`/set_birthday` - Установить свою дату рождения\n"
            "`/birthday` - Посмотреть дату рождения пользователя\n"
            "`/warn` - Выдать предупреждение участнику\n"
            "`/рассылка` - Отправить сообщение участникам с определенной ролью"
        ),
        inline=False
    )
    
    embed.add_field(
        name="Обычные команды",
        value=(
            "`!help` - Показать это сообщение с помощью\n"
            "`!sync` - Принудительная синхронизация slash-команд"
        ),
        inline=False
    )
    
    embed.set_footer(text="Бот для управления анкетами и модерацией сервера Prostovski")
    await ctx.send(embed=embed)

TOKEN = "MTQ0MjE2MTQ2NTg1ODU5MjgxOA.GP2hkc.UhX-Vee6uuxxfeKxpFQv_ihtAMhYAttxD-aea8"
if not TOKEN:
    print("Ошибка: токен бота не найден!")
else:
    bot.run(TOKEN)
