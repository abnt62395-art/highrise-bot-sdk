import ssl
import truststore
truststore.inject_into_ssl()

import json
import asyncio
import random
from datetime import datetime, timedelta
from highrise import BaseBot, User
from highrise.models import Position, CurrencyItem, AnchorPosition, Item

class Bot(BaseBot):
    def __init__(self):
        super().__init__()
        self.OWNER_ID = "6847ca6e76c0315c09c3b483"
        self.tasks = {} # لضمان عمل الرقص التكراري
        self.following = False
        self.vip_allowed_guests = []
        self.frozen_users = {}
        self.muted_users = []
        self.flying_punishment = {}
        
        # تحميل الأدمن من الملف
        try:
            with open("admins.json", "r") as f:
                self.admin_ids = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.admin_ids = [self.OWNER_ID]

        # تحميل الـ VIP من الملف
        try:
            with open("vip_users.json", "r") as f:
                self.vip_users = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.vip_users = {}

    async def fly_punishment_task(self, user_id):
        while user_id in self.flying_punishment:
            new_pos = Position(random.randint(0, 10), 0, random.randint(0, 10), "FrontRight")
            await self.highrise.teleport(user_id, new_pos)
            await asyncio.sleep(3) # تغيير المكان كل ثانية
    
       # مثال لما يجب أن يكون عليه كود إضافة الأدمن
    def add_admin(self, admin_id):
        if admin_id not in self.admin_ids:
            self.admin_ids.append(admin_id)
            with open("admins.json", "w") as f:
                json.dump(self.admin_ids, f) # حفظ القائمة كاملةdef add_admin(self, admin_id):
        if admin_id not in self.admin_ids:
            self.admin_ids.append(admin_id)
            with open("admins.json", "w") as f:
                json.dump(self.admin_ids, f) # حفظ القائمة كاملة

    async def on_tip(self, sender: User, receiver: User, tip: CurrencyItem) -> None:
        if receiver.id == self.OWNER_ID:
            amount = tip.amount
            
            # تحديد المدة بناءً على كمية القولد
            if amount >= 100:
                days = 30  # شهر كامل
            elif amount >= 10:
                days = 1   # يوم واحد
            else:
                await self.highrise.chat(f"شكراً {sender.username} على الهدية! لكن الـ VIP يحتاج 10 قولد على الأقل.")
                return

            # حساب تاريخ الانتهاء وحفظه
            expiry_date = datetime.now() + timedelta(days=days)
            self.vip_users[sender.id] = expiry_date.isoformat()
            
            # حفظ البيانات في ملف vip_users.json
            with open("vip_users.json", "w") as f:
                json.dump(self.vip_users, f)
            
            await self.highrise.chat(f"شكراً {sender.username}! تم تفعيل الـ VIP لديك لمدة {days} يوم. ✨")

    def check_vip(self, user_id):
        # 1. إذا كان المالك، فهو VIP دائماً
        if user_id == self.OWNER_ID:
            return True
        
        # 2. إذا لم يكن في القائمة أصلاً
        if user_id not in self.vip_users:
            return False
        
        # 3. التحقق من التاريخ
        expiry_date_str = self.vip_users[user_id]
        expiry_date = datetime.fromisoformat(expiry_date_str)
        
        if datetime.now() < expiry_date:
            return True
        else:
            # انتهى الوقت، نحذفه ونحفظ
            del self.vip_users[user_id]
            with open("vip_users.json", "w") as f:
                json.dump(self.vip_users, f)
            return False

    async def check_vip_expiry(self):
        # هذه الدالة تتفقد يومياً أو عند كل دخول
        for uid, expiry_str in list(self.vip_users.items()):
            expiry = datetime.fromisoformat(expiry_str)
            if datetime.now() > expiry:
                del self.vip_users[uid]
                # إرسال تنبيه
                await self.highrise.send_whisper(uid, "انتهت فترة اشتراكك في الـ VIP. ننتظر عودتك!")
        
        # حفظ التحديث
        with open("vip_users.json", "w") as f:
            json.dump(self.vip_users, f)

    async def on_user_join(self, user: User, position: Position):
        welcomes = [
            f"أهلاً وسهلاً {user.username}! نورت المكان ✨",
            f"يا هلا والله {user.username}، البيت بيتك! 🏠",
            f"منورنا يا {user.username}، نتمنى لك وقتاً ممتعاً معنا! 😊",
            f"يا أهلاً ومرحباً {user.username}، الغرفة ازدادت جمالاً بقدومك! 💖",
            f"مرحباً {user.username}، وجودك أسعدنا! 🌟",
            f"أهلاً {user.username}، استمتع بوقتك في غرفتنا المميزة! 🚀"
        ]
        await self.highrise.chat(random.choice(welcomes))

    async def on_user_move(self, user: User, pos: Position):
        # 1. نظام التثبيت (أولوية قصوى)
        if user.id in self.frozen_users:
            await self.highrise.teleport(user.id, self.frozen_users[user.id])
            return 

        # 2. نظام المتابعة (إذا كان الأونر يتبع البوت)
        if self.following and user.id == self.OWNER_ID:
            await self.highrise.walk_to(pos)
            return

        # 3. نظام حماية الطوابق
        if isinstance(pos, Position):
            is_top_floor = pos.y > 15 
            
            is_admin = user.id in self.admin_ids
            is_vip = self.check_vip(user.id) # استخدام الدالة الذكية للتحقق من التاريخ
            is_allowed = user.username.lower() in self.vip_allowed_guests
            
            if is_top_floor and not (is_admin or is_vip or is_allowed):
                # تليبورت للطابق الأول
                await self.highrise.teleport(user.id, Position(5, 0, 7, "FrontRight"))
                await self.highrise.chat(f"عذراً {user.username}، هذا الطابق للمشتركين فقط.")


    async def on_user_leave(self, user: User):
        if user.username.lower() in self.vip_allowed_guests:
            self.vip_allowed_guests.remove(user.username.lower())
   
    async def emote_loop(self, user_id, emote_id):
        # هذه الدالة ستستمر بالعمل طالما البوت في الرقصة
        while True:
            try:
                await self.highrise.send_emote(emote_id, user_id)
                await asyncio.sleep(5) # الوقت بين كل رقصة وأخرى (بالثواني)
            except Exception as e:
                print(f"توقف الرقص: {e}")
                break

    async def on_chat(self, user: User, message: str) -> None:
        if user.id in self.frozen_users:
            await self.highrise.teleport(user.id, self.frozen_users[user.id])
            return
        if user.username.lower() in self.muted_users: return
         
        # مثال داخل دالة on_message:
        if message.startswith("ميلاف!"):
           if user.id not in self.admin_ids: # التحقق من القائمة المحدثة
                await self.highrise.chat("عذراً، هذا الأمر للأدمن فقط.")
                return
    # كملي باقي الكود هنا...

        parts = message.strip().split()
        if not parts: return
        cmd = parts[0].lower()
        
        if message.lower() == "لبس":
            if user.id == self.OWNER_ID:
                # هذه القائمة تستخدم فقط ما يملكه البوت حالياً في مخزونه
                new_outfit = [
                    # الجسم والأساسيات
                    Item(type='clothing', id='body-flesh', amount=1, active_palette=0),
                    Item(type='clothing', id='eye-n_octhrsupport2024almond', amount=1, active_palette=0),
                    Item(type='clothing', id='eyebrow-n_basic2018newbrows07', amount=1, active_palette=0),
                    
                    # الملامح (الجديدة)
                    Item(type='clothing', id='nose-n_octhrsupport2024blushednose', amount=1, active_palette=0),
                    Item(type='clothing', id='mouth-n_threadexchange2026set3mouth', amount=1, active_palette=0),
                    Item(type='clothing', id='freckle-n_basic2018freckle04', amount=1, active_palette=0),
                    
                    # الشعر
                    Item(type='clothing', id='hair_front-n_octhrsupport2024halfgrabshort', amount=1, active_palette=0),
                    Item(type='clothing', id='hair_back-n_hrideas2026prestigemusewaves', amount=1, active_palette=0),
                    
                    # الفستان والحذاء والإكسسوار
                    Item(type='clothing', id='dress-n_fullthrottle2026set2tinydress', amount=1, active_palette=0),
                    Item(type='clothing', id='shoes-n_fullthrottle2026set2leatherboots', amount=1, active_palette=0),
                    Item(type='clothing', id='handbag-n_MothersDay2018bouquet', amount=1, active_palette=0)
                ]
                
                try:
                    await self.highrise.set_outfit(new_outfit)
                    await self.highrise.chat("تم تحديث اللبس بستايل جديد من مخزونك! ✨")
                except Exception as e:
                    await self.highrise.chat(f"حدث خطأ: {e}")
                    print(f"تفاصيل الخطأ: {e}")

        if message.lower() == "جرد":
            if user.id == self.OWNER_ID:
                # نحصل على الكائن أولاً
                response = await self.highrise.get_inventory()
                
                # نستخدم .items للوصول إلى القائمة الفعلية
                print("--- مخزون البوت الحالي ---")
                for item in response.items: 
                    print(f"ID: {item.id}")
                
                await self.highrise.chat("تمت طباعة المخزون في الـ Terminal، انظري للشاشة السوداء!")

        if message.lower() == "شكل":
            if user.id == self.OWNER_ID:
                outfit_response = await self.highrise.get_my_outfit()
                print("--- زي البوت الحالي في السيرفر ---")
                print(outfit_response.outfit)
                await self.highrise.chat("تمت طباعة تفاصيل الزي الحالي في الـ Terminal.")
        
        if message.startswith("شراء "):
            if user.id == self.OWNER_ID:
                item_id = message.replace("شراء ", "").strip()
                try:
                    # ننتظر رد السيرفر الفعلي
                    await self.highrise.buy_item(item_id)
                    await self.highrise.chat(f"تمت عملية الشراء بنجاح: {item_id} ✅")
                except Exception as e:
                    # هنا سيكتب البوت سبب فشل الشراء الحقيقي
                    await self.highrise.chat(f"فشل الشراء: {e}")
                    print(f"تفاصيل الخطأ من السيرفر: {e}")

# تصحيح أمر مكاني
        if cmd == "مكاني":
            room_users = await self.highrise.get_room_users()
            for u, pos in room_users.content:
                if u.id == user.id:
                    if isinstance(pos, Position):
                        await self.highrise.chat(f"إحداثياتك: X={pos.x}, Y={pos.y}, Z={pos.z}")
                    else:
                        await self.highrise.chat("أنت جالس على أثاث، لا يمكن قراءة إحداثياتك الحالية.")
                    break

        # أوامر المالك
        if user.id == self.OWNER_ID:
            if cmd == "ضيف" and len(parts) > 2 and parts[1] == "ادمن":
                self.admin_ids.append(parts[2].replace("@", ""))
                await self.highrise.chat("تمت إضافة الأدمن.")
           
            elif cmd == "اختصار" and len(parts) > 2:
                self.shortcuts[parts[1]] = parts[2].replace("@", "")
            elif cmd == "تعال":
                room_users = await self.highrise.get_room_users()
                # البحث عن موقعكِ الحالي (المالك)
                owner_pos = next((pos for u, pos in room_users.content if u.id == self.OWNER_ID), None)
                if owner_pos:
                    await self.highrise.walk_to(owner_pos)
                    await self.highrise.chat("حاضر، أنا قادم إليكِ!")
            elif cmd == "الحقني":
                self.following = True
            elif cmd == "وقف":
                self.following = False

# أوامر الإدارة
       # يجب أن يكون استخراج الأمر والاسم في الأعلى هكذا:
        parts = message.split()
        cmd = parts[0].replace("!", "") # استخراج الأمر مثل "طرد"
        target_name = parts[1].lower() if len(parts) > 1 else None
        
        # أمر الطرد (Kick)
        if cmd == "طرد" and target_name:
            room_users = await self.highrise.get_room_users()
            target_id = next((u.id for u, _ in room_users.content if u.username.lower() == target_name), None)
            if target_id:
                await self.highrise.kick_user(target_id)
                await self.highrise.chat(f"تم طرد {target_name}")

        # أمر السحب (سحب)
        elif cmd in ["سحب", "جيب", "هات"] and target_name:
            room_users = await self.highrise.get_room_users()
            # البحث عن إحداثيات البوت نفسه (أنتِ)
            my_pos = next((pos for u, pos in room_users.content if u.id == self.bot_id), None)
            target_id = next((u.id for u, _ in room_users.content if u.username.lower() == target_name), None)
            
            if target_id and my_pos:
                await self.highrise.teleport(target_id, my_pos)

        # أوامر عامة
        if cmd.isdigit():
            await self.highrise.send_emote(f"dance-loop-{cmd}", user.id)
        elif cmd in ["فوق", "تحت"]:
            pos = Position(13,10,14, "FrontRight") if cmd == "فوق" else Position(5, 0, 7, "FrontRight")
            await self.highrise.teleport(user.id, pos)
        
# أوامر الرقص بالأرقام
        if cmd.isdigit():
            if cmd == "0":
                # إيقاف التكرار إذا كان موجوداً
                if user.id in self.tasks:
                    self.tasks[user.id].cancel()
                    del self.tasks[user.id]
                await self.highrise.send_emote("emote-idle-celebrate", user.id)
                await self.highrise.chat("تم إيقاف التكرار.")
            else:
                index = int(cmd) - 1
                if 0 <= index < len(self.emotes_list):
                    emote_name = self.emotes_list[index]
                    
                    # إيقاف أي رقصة سابقة لنفس المستخدم قبل البدء بالجديدة
                    if user.id in self.tasks:
                        self.tasks[user.id].cancel()
                    
                    # تشغيل التكرار في خلفية البوت
                    self.tasks[user.id] = asyncio.create_task(self.repeat_emote(user.id, emote_name))
                    await self.highrise.chat(f"جاري تكرار رقصة: {emote_name} ✨")
                else:
                    await self.highrise.chat(f"الرقم غير موجود! متاح من 1 إلى {len(self.emotes_list)}")
        
        elif cmd == "توقف":
            if user.id in self.tasks:
                self.tasks[user.id].cancel()
                del self.tasks[user.id]
            await self.highrise.send_emote("emote-idle-celebrate", user.id)
            await self.highrise.chat("تم إيقاف التكرار.")
            
        # أمر الـ VIP
        if message.lower() == "vip":
            # التحقق إذا كان الشخص أدمن أو مشترك (VIP)
            if user.id in self.admin_ids or user.id in self.vip_users:
                # غيري الأرقام (7.5, 18, 7.5) إلى إحداثيات الطابق الأخير عندك
                # استخدمي أمر !مكاني في الطابق الأخير لمعرفة الإحداثيات
                await self.highrise.teleport(user.id, Position(16, 16, 16, "FrontRight"))
                await self.highrise.chat(f"أهلاً بك في طابق الـ VIP، {user.username}!")
            else:
           
             await self.highrise.chat(f"عذراً {user.username}، هذا الطابق للأدمن والمشتركين فقط.")

        if message.startswith("نسخ"):
            parts = message.split()
            if len(parts) > 1:
                target_username = parts[1].replace("@", "")
                room_users = await self.highrise.get_room_users()
                
                # البحث عن الشخص في الغرفة
                for user_item, _ in room_users.content:
                    if user_item.username.lower() == target_username.lower():
                        # هنا التعديل المهم: استخدام .outfit لاستخراج القائمة
                        response = await self.highrise.get_user_outfit(user_item.id)
                        
                        # طباعة القائمة بتنسيق يسهل نسخه
                        print(f"--- قائمة ملابس {target_username} ---")
                        print(response.outfit) 
                        print("---------------------------------")
                        
                        await self.highrise.chat(f"تم نسخ مظهر {target_username}، انظري للشاشة السوداء (Terminal)!")
                        break
            else:
                await self.highrise.chat("الرجاء كتابة اسم المستخدم بعد الأمر: !نسخ @اسم")  

             
            is_vip = self.check_vip(user.id)
            if is_vip:
