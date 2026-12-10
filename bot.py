import hashlib
from itertools import combinations
import json
import math
import os
import random
import re
import threading
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
import telebot

TOKEN = os.environ.get(
    "BOT_TOKEN", "9263601739:AAF3oLka_Q_t319WpQEtM5WmvgMaSdO1p9s"
)
bot = telebot.TeleBot(TOKEN)

ADMIN_ID = int(os.environ.get("ADMIN_ID", "5393257255"))
CHANNEL_USERNAME = os.environ.get("CHANNEL_USERNAME", "@TheSpiderTemple")
LOCAL_TZ = ZoneInfo(os.environ.get("BOT_TIMEZONE", "Asia/Yekaterinburg"))
CUSTOM_BRACELET_PRICE = int(os.environ.get("CUSTOM_BRACELET_PRICE", "1200"))
CUSTOM_LANYARD_PRICE = int(os.environ.get("CUSTOM_LANYARD_PRICE", "950"))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CUSTOM_CATALOG_FILE = os.path.join(BASE_DIR, "custom_catalog.json")
PRODUCT_VARIANTS_FILE = os.path.join(BASE_DIR, "product_variants.json")

SUPABASE_URL = os.environ.get(
    "SUPABASE_URL", "https://cztrrtvajptalfjdfpmy.supabase.co"
)
SUPABASE_KEY = os.environ.get(
    "SUPABASE_KEY", "sb_publishable_2HnmPT650giFwrbjE8G4IQ_2GYLbPQ-"
)

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation",
}

EMPTY_TOKENS = {"-", "—", "–", "нет", "без", "пропустить", "пусто"}

# Эмодзи-кружочки для автоматического формирования кнопок цветов и сочетаний
COLOR_EMOJI = {
    "черный": "⚫",
    "чёрный": "⚫",
    "песочный": "🟠",
    "красный": "🔴",
    "сиреневый": "🟣",
    "фиолетовый": "🟣",
    "желтый": "🟡",
    "жёлтый": "🟡",
    "серый": "⚪",
    "белый": "⚪",
    "зеленый": "🟢",
    "зелёный": "🟢",
    "синий": "🔵",
    "коричневый": "🟤",
    "оранжевый": "🟠",
    "бирюзовый": "🔵",
}
DEFAULT_COLOR_EMOJI = "🎨"
COMBO_ROWS_PER_PAGE = 3  # 3 ряда * 2 кнопки = 6 вариантов на страницу

user_carts = {}
user_selected_colors = {}
user_color_pages = {}
checkout_states = {}
admin_states = {}
channel_publish_states = {}
custom_builder_states = {}
schedule_states = {}
_cm_saving_locks = set()
_autopost_lock = threading.Lock()
_last_autopost_ts = 0.0
_fallback_schedules = [
    {"id": "default_1700", "time_str": "17:00", "enabled": True}
]

CATEGORIES = {
    "bracelets": "Браслеты",
    "lanyards": "Брелоки / Темляки",
    "beads": "Бусины, фигурки",
    "runes_set": "Руны: Полный набор",
    "runes_single": "Руны: Отдельные руны",
}

ADD_PRODUCT_CATEGORIES = {
    "bracelets": "Браслеты",
    "lanyards": "Брелоки / Темляки",
    "beads": "Бусины, фигурки",
    "runes_set": "Руны: Полный набор",
    "runes_single": "Руны: Отдельные руны",
    "custom_materials": "🧩 Материалы и бусины (только кастом)",
}

EDITABLE_FIELD_LABELS = {
    "name": "Название",
    "price": "Цена (₽)",
    "material": "Материал",
    "meaning": "Значение",
    "time": "Срок изготовления",
    "photo": "Фото",
}

QUICK_ALARM_TIMES = ["10:00", "13:00", "17:00", "20:00", "22:00"]

DEFAULT_PARACORD_THICKNESS_OPTIONS = [
    ("4 мм (плотный)", "4 мм"),
    ("2 мм (тонкий)", "2 мм"),
]

DEFAULT_PARACORD_COLORS = [
    {"name": "Армейский зелёный", "photo": None, "material": "Паракорд"},
    {"name": "Чёрный", "photo": None, "material": "Паракорд"},
    {"name": "Красный", "photo": None, "material": "Паракорд"},
    {"name": "Серый", "photo": None, "material": "Паракорд"},
    {"name": "Сиреневый меланж", "photo": None, "material": "Паракорд"},
    {"name": "Бирюзовый", "photo": None, "material": "Паракорд"},
    {"name": "Оранжевый", "photo": None, "material": "Паракорд"},
    {"name": "Жёлтый", "photo": None, "material": "Паракорд"},
]

DEFAULT_PARACORD_WEAVES = [
    {"name": "Кобра", "photo": None, "material": "Паракорд", "color": None},
    {"name": "Змеиный узел", "photo": None, "material": "Паракорд", "color": None},
    {
        "name": "Бриллиантовый узел",
        "photo": None,
        "material": "Паракорд",
        "color": None,
    },
]

DEFAULT_BEADS = [
    {
        "id": "bead_samurai",
        "name": "Самурайский шлем",
        "photo": None,
        "extra_price": 0,
        "shop_price": None,
        "material": None,
        "color": None,
        "color_variants": [],
        "for_bracelet": True,
        "for_lanyard": True,
    },
    {
        "id": "bead_oni",
        "name": "Маска Они",
        "photo": None,
        "extra_price": 0,
        "shop_price": None,
        "material": None,
        "color": None,
        "color_variants": [],
        "for_bracelet": True,
        "for_lanyard": True,
    },
    {
        "id": "bead_skull",
        "name": "Череп",
        "photo": None,
        "extra_price": 0,
        "shop_price": None,
        "material": None,
        "color": None,
        "color_variants": [],
        "for_bracelet": True,
        "for_lanyard": True,
    },
    {
        "id": "bead_beast",
        "name": "Лев / Тигр",
        "photo": None,
        "extra_price": 0,
        "shop_price": None,
        "material": None,
        "color": None,
        "color_variants": [],
        "for_bracelet": True,
        "for_lanyard": True,
    },
    {
        "id": "bead_rune",
        "name": "Руна",
        "photo": None,
        "extra_price": 0,
        "shop_price": None,
        "material": None,
        "color": None,
        "color_variants": [],
        "for_bracelet": True,
        "for_lanyard": True,
    },
    {
        "id": "bead_multi",
        "name": "Несколько бусин",
        "photo": None,
        "extra_price": 0,
        "shop_price": None,
        "material": None,
        "color": None,
        "color_variants": [],
        "for_bracelet": True,
        "for_lanyard": True,
    },
    {
        "id": "bead_none",
        "name": "Без бусин",
        "photo": None,
        "extra_price": 0,
        "shop_price": None,
        "material": None,
        "color": None,
        "color_variants": [],
        "for_bracelet": True,
        "for_lanyard": True,
    },
]

CLASP_OPTIONS = [
    ("Фастекс / пряжка", "Фастекс / пряжка"),
    ("Петля и узел", "Петля и узел"),
    ("Карабин / замок", "Карабин / замок"),
    ("Без застёжки", "Без застёжки"),
]

LANYARD_MOUNT_OPTIONS = [
    ("Петля на нож / молнию", "Петля на нож / молнию"),
    ("Карабин", "Карабин"),
    ("Кольцо под ключи", "Кольцо под ключи"),
    ("Без крепления", "Без крепления"),
]

ELASTIC_BEAD_COLORS = [
    ("Чёрные бусы", "Чёрные бусы"),
    ("Белые / молочные", "Белые / молочные"),
    ("Цветной микс", "Цветной микс"),
    ("Красные бусы", "Красные бусы"),
    ("Синие / бирюзовые", "Синие / бирюзовые"),
    ("Зелёные бусы", "Зелёные бусы"),
]

ELASTIC_PATTERN_OPTIONS = [
    ("Ровный ряд", "Ровный ряд"),
    ("Чередование цветов", "Чередование цветов"),
    ("С акцентной бусиной", "С акцентной бусиной"),
]


def is_empty_criterion(text):
  if text is None:
    return True
  cleaned = str(text).strip().lower()
  return not cleaned or cleaned in EMPTY_TOKENS


def build_material_string(material_val, color_val):
  mat = None if is_empty_criterion(material_val) else str(material_val).strip()
  col = None if is_empty_criterion(color_val) else str(color_val).strip()
  if mat and col:
    return f"{mat}, Цвет: {col}"
  if mat:
    return mat
  if col:
    return f"Цвет: {col}"
  return None


def _skip_markup(callback_data, label="⏭ Пропустить"):
  kb = telebot.types.InlineKeyboardMarkup()
  kb.add(telebot.types.InlineKeyboardButton(label, callback_data=callback_data))
  return kb


def _parse_variants_raw(raw):
  if not raw:
    return []
  if isinstance(raw, list):
    return [str(x).strip() for x in raw if str(x).strip()]
  if isinstance(raw, str):
    s = raw.strip()
    if not s:
      return []
    if s.startswith("["):
      try:
        parsed = json.loads(s)
        if isinstance(parsed, list):
          return [str(x).strip() for x in parsed if str(x).strip()]
      except Exception:
        pass
    return [part.strip() for part in s.split(",") if part.strip()]
  return []


def get_color_circle(color_name):
  low = str(color_name or "").strip().lower()
  if low in COLOR_EMOJI:
    return COLOR_EMOJI[low]
  for key, emoji_val in COLOR_EMOJI.items():
    if key in low:
      return emoji_val
  return DEFAULT_COLOR_EMOJI


def get_base_colors_for_item(item_id, item_dict=None):
  raw = get_item_color_variants(item_id, item_dict)
  cleaned = []
  seen = set()
  for entry in raw:
    for part in str(entry).split("+"):
      name = part.strip()
      if name and name.lower() not in seen:
        seen.add(name.lower())
        cleaned.append(name)
  return cleaned


def build_color_submenu_options(base_colors, base_color):
  """
  Возвращает:
  - single_opt: {"value": base_color, "label": f"{emoji} Только {base_color}"}
  - pair_opts: сочетания base_color с остальными цветами из base_colors
  """
  e_base = get_color_circle(base_color)
  single_opt = {
      "value": base_color,
      "label": f"{e_base} Только {base_color}",
  }
  pair_opts = []
  base_low = base_color.strip().lower()
  for other in base_colors:
    if other.strip().lower() == base_low:
      continue
    e_other = get_color_circle(other)
    pair_opts.append({
        "value": f"{base_color} + {other}",
        "label": f"{e_base}{e_other} {base_color} + {other}",
    })
  return single_opt, pair_opts


def generate_color_combinations(colors_list):
  cleaned = []
  seen = set()
  for c in colors_list or []:
    name = str(c).strip()
    if name and name.lower() not in seen:
      seen.add(name.lower())
      cleaned.append(name)

  if not cleaned:
    return []

  if len(cleaned) == 1:
    c = cleaned[0]
    return [{"value": c, "label": f"{get_color_circle(c)} {c}"}]

  if any("+" in c for c in cleaned):
    result = []
    for combo_str in cleaned:
      parts = [p.strip() for p in combo_str.split("+", 1)]
      if len(parts) == 2 and parts[0] and parts[1]:
        e1 = get_color_circle(parts[0])
        e2 = get_color_circle(parts[1])
        result.append({
            "value": f"{parts[0]} + {parts[1]}",
            "label": f"{e1}{e2} {parts[0]} + {parts[1]}",
        })
      else:
        result.append({
            "value": combo_str,
            "label": f"{get_color_circle(combo_str)} {combo_str}",
        })
    return result

  combos = []
  for c1, c2 in combinations(cleaned, 2):
    e1 = get_color_circle(c1)
    e2 = get_color_circle(c2)
    combos.append({
        "value": f"{c1} + {c2}",
        "label": f"{e1}{e2} {c1} + {c2}",
    })
  return combos


def _load_local_variants():
  if os.path.exists(PRODUCT_VARIANTS_FILE):
    try:
      with open(PRODUCT_VARIANTS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        if isinstance(data, dict):
          return {str(k): _parse_variants_raw(v) for k, v in data.items()}
    except Exception as e:
      print(f"Ошибка чтения локальных вариантов цветов: {e}")
  return {}


def _save_local_variants(data):
  try:
    with open(PRODUCT_VARIANTS_FILE, "w", encoding="utf-8") as f:
      json.dump(data, f, ensure_ascii=False, indent=2)
  except Exception as e:
    print(f"Ошибка записи локальных вариантов цветов: {e}")


def get_item_color_variants(item_id, item_dict=None):
  local_map = _load_local_variants()
  sid = str(item_id)
  if sid in local_map:
    return local_map[sid]
  if isinstance(item_dict, dict):
    parsed = _parse_variants_raw(item_dict.get("color_variants"))
    if parsed:
      return parsed
  return []


def set_item_color_variants(item_id, variants_list):
  sid = str(item_id)
  cleaned = []
  seen = set()
  for v in variants_list or []:
    name = str(v).strip()
    if name and name.lower() not in seen:
      seen.add(name.lower())
      cleaned.append(name)

  local_map = _load_local_variants()
  local_map[sid] = cleaned
  _save_local_variants(local_map)

  try:
    url = f"{SUPABASE_URL}/rest/v1/products?id=eq.{sid}"
    requests.patch(
        url,
        headers=HEADERS,
        json={"color_variants": cleaned},
        timeout=5,
    )
  except Exception:
    pass
  return cleaned


def _default_custom_catalog():
  return {
      "colors": [dict(x) for x in DEFAULT_PARACORD_COLORS],
      "weaves": [dict(x) for x in DEFAULT_PARACORD_WEAVES],
      "beads": [dict(x) for x in DEFAULT_BEADS],
  }


def _normalize_cm_entry(kind, entry):
  mat = (
      None
      if is_empty_criterion(entry.get("material"))
      else str(entry.get("material")).strip()
  )
  col = (
      None
      if is_empty_criterion(entry.get("color"))
      else str(entry.get("color")).strip()
  )
  variants = _parse_variants_raw(entry.get("color_variants"))
  raw_shop_price = entry.get("shop_price")
  shop_price = (
      int(raw_shop_price)
      if raw_shop_price is not None and str(raw_shop_price).strip() != ""
      else None
  )
  return {
      "id": entry.get("id") or f"{kind}_{uuid.uuid4().hex[:8]}",
      "name": entry.get("name"),
      "photo": entry.get("photo"),
      "extra_price": int(entry.get("extra_price") or 0),
      "shop_price": shop_price,
      "material": mat,
      "color": col,
      "color_variants": variants,
      "for_bracelet": bool(
          entry.get("for_bracelet")
          if entry.get("for_bracelet") is not None
          else True
      ),
      "for_lanyard": bool(
          entry.get("for_lanyard")
          if entry.get("for_lanyard") is not None
          else True
      ),
  }


def _load_local_custom_catalog():
  if os.path.exists(CUSTOM_CATALOG_FILE):
    try:
      with open(CUSTOM_CATALOG_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        if isinstance(data, dict):
          base = _default_custom_catalog()
          for kind, bucket in (
              ("color", "colors"),
              ("weave", "weaves"),
              ("bead", "beads"),
          ):
            if isinstance(data.get(bucket), list):
              base[bucket] = [
                  _normalize_cm_entry(kind, x) for x in data[bucket]
              ]
          return base
    except Exception as e:
      print(f"Ошибка чтения локального справочника кастомов: {e}")
  return _default_custom_catalog()


def _save_local_custom_catalog(data):
  try:
    with open(CUSTOM_CATALOG_FILE, "w", encoding="utf-8") as f:
      json.dump(data, f, ensure_ascii=False, indent=2)
  except Exception as e:
    print(f"Ошибка записи локального справочника кастомов: {e}")


def load_custom_catalog(sync_remote=False):
  data = _load_local_custom_catalog()
  if not sync_remote:
    return data
  try:
    url = f"{SUPABASE_URL}/rest/v1/custom_catalog?select=*"
    resp = requests.get(url, headers=HEADERS, timeout=5)
    if resp.status_code == 200:
      rows = resp.json()
      if isinstance(rows, list) and rows:
        colors, weaves, beads = [], [], []
        for r in rows:
          kind = r.get("kind")
          entry = _normalize_cm_entry(kind, r)
          if not entry["name"]:
            continue
          if kind == "color":
            colors.append(entry)
          elif kind == "weave":
            weaves.append(entry)
          elif kind == "bead":
            beads.append(entry)
        if colors:
          data["colors"] = colors
        if weaves:
          data["weaves"] = weaves
        if beads:
          data["beads"] = beads
        _save_local_custom_catalog(data)
  except Exception:
    pass
  return data


def save_custom_catalog_entry(kind, entry):
  data = load_custom_catalog(sync_remote=False)
  bucket_map = {"color": "colors", "weave": "weaves", "bead": "beads"}
  bucket = bucket_map.get(kind)
  if not bucket:
    return
  norm = _normalize_cm_entry(kind, entry)
  data[bucket].append(norm)
  _save_local_custom_catalog(data)

  try:
    url = f"{SUPABASE_URL}/rest/v1/custom_catalog"
    payload = {
        "id": norm["id"],
        "kind": kind,
        "name": norm.get("name"),
        "photo": norm.get("photo"),
        "extra_price": int(norm.get("extra_price") or 0),
        "for_bracelet": bool(norm.get("for_bracelet", True)),
        "for_lanyard": bool(norm.get("for_lanyard", True)),
    }
    requests.post(url, headers=HEADERS, json=payload, timeout=5)
  except Exception:
    pass


def update_custom_catalog_entry(kind, index, updates):
  data = load_custom_catalog(sync_remote=False)
  bucket_map = {"color": "colors", "weave": "weaves", "bead": "beads"}
  bucket = bucket_map.get(kind)
  if not bucket or index < 0 or index >= len(data[bucket]):
    return None
  entry = dict(data[bucket][index])
  entry.update(updates)
  norm = _normalize_cm_entry(kind, entry)
  data[bucket][index] = norm
  _save_local_custom_catalog(data)

  if norm.get("id"):
    try:
      url = f"{SUPABASE_URL}/rest/v1/custom_catalog?id=eq.{norm['id']}"
      payload = {
          "name": norm.get("name"),
          "photo": norm.get("photo"),
          "extra_price": int(norm.get("extra_price") or 0),
          "for_bracelet": bool(norm.get("for_bracelet", True)),
          "for_lanyard": bool(norm.get("for_lanyard", True)),
      }
      requests.patch(url, headers=HEADERS, json=payload, timeout=5)
    except Exception:
      pass
  return norm


def delete_custom_catalog_entry(kind, index):
  data = load_custom_catalog(sync_remote=False)
  bucket_map = {"color": "colors", "weave": "weaves", "bead": "beads"}
  bucket = bucket_map.get(kind)
  if not bucket or index < 0 or index >= len(data[bucket]):
    return False
  removed = data[bucket].pop(index)
  _save_local_custom_catalog(data)
  if removed.get("id"):
    try:
      url = f"{SUPABASE_URL}/rest/v1/custom_catalog?id=eq.{removed['id']}"
      requests.delete(url, headers=HEADERS, timeout=5)
    except Exception:
      pass
  return True


def add_bead_to_main_beads_category(
    name,
    photo_id,
    price,
    material=None,
    color=None,
    color_variants=None,
    time_str=None,
):
  generated_id = str(uuid.uuid4())
  full_mat = build_material_string(material, color)
  variants = _parse_variants_raw(color_variants)
  payload = {
      "id": generated_id,
      "category": "beads",
      "name": name,
      "price": int(price) if price is not None else None,
      "material": full_mat,
      "meaning": None,
      "time": None if is_empty_criterion(time_str) else time_str,
      "photo": photo_id,
  }
  try:
    url = f"{SUPABASE_URL}/rest/v1/products"
    res = requests.post(url, headers=HEADERS, json=payload, timeout=6)
    if res.status_code in [200, 201]:
      if variants:
        try:
          set_item_color_variants(generated_id, variants)
        except Exception:
          pass
      return True, generated_id
    return False, f"HTTP {res.status_code}: {res.text[:200]}"
  except Exception as e:
    return False, str(e)


def escape_html(text):
  if text is None:
    return ""
  return (
      str(text)
      .replace("&", "&amp;")
      .replace("<", "&lt;")
      .replace(">", "&gt;")
  )


def reset_menu_button():
  try:
    bot.set_chat_menu_button(menu_button=telebot.types.MenuButtonCommands())
  except Exception as e:
    print(f"Ошибка сброса кнопки меню: {e}")


def format_customer_html(user_info, chat_id):
  username = getattr(user_info, "username", None)
  bot_username = (bot.get_me().username or "").lower()
  if username and username.lower() != bot_username:
    return f"@{escape_html(username)}"
  first_name = getattr(user_info, "first_name", None) or "Клиент"
  return f'<a href="tg://user?id={chat_id}">{escape_html(first_name)}</a>'


def format_db_user_html(row):
  chat_id = row.get("chat_id")
  username = row.get("username")
  first_name = row.get("first_name") or ""
  last_name = row.get("last_name") or ""
  full_name = f"{first_name} {last_name}".strip() or "Без имени"

  if username:
    user_link = f"@{escape_html(username)}"
  else:
    user_link = f'<a href="tg://user?id={chat_id}">{escape_html(full_name)}</a>'

  name_part = f" ({escape_html(full_name)})" if username else ""
  seen = row.get("last_seen") or ""
  seen_short = str(seen)[:16].replace("T", " ") if seen else ""
  seen_part = f" — <i>{escape_html(seen_short)}</i>" if seen_short else ""
  return f"{user_link}{name_part} [<code>{chat_id}</code>]{seen_part}"


def load_products():
  local_variants = _load_local_variants()
  try:
    url = f"{SUPABASE_URL}/rest/v1/products?select=*"
    response = requests.get(url, headers=HEADERS, timeout=8)
    if response.status_code == 200:
      rows = response.json()
      products_dict = {}
      for row in rows:
        cat = str(row.get("category") or "").strip().lower()
        if cat == "custom_materials":
          continue
        p_id = str(row.get("id"))
        db_vars = _parse_variants_raw(row.get("color_variants"))
        variants = (
            local_variants.get(p_id) if p_id in local_variants else db_vars
        )
        products_dict[p_id] = {
            "category": row.get("category"),
            "name": row.get("name"),
            "photo": row.get("photo"),
            "price": row.get("price"),
            "material": row.get("material"),
            "meaning": row.get("meaning"),
            "time": row.get("time"),
            "color_variants": variants,
        }
      return products_dict
  except Exception as e:
    print(f"Ошибка загрузки из Supabase: {e}")
  return {}


def get_category_items(products_dict, cat_key):
  cat_items = []
  target_cat = str(cat_key).strip().lower()
  if target_cat == "custom_materials":
    return []
  for item_id, item in products_dict.items():
    if isinstance(item, dict):
      item_cat = str(item.get("category", "")).strip().lower()
      if item_cat == "custom_materials":
        continue
      if (
          item_cat == target_cat
          or (target_cat == "bracelets" and "браслет" in item_cat)
          or (
              target_cat == "beads"
              and ("бусин" in item_cat or "фигурк" in item_cat)
          )
          or (target_cat == "runes_set" and "runes_set" in item_cat)
          or (target_cat == "runes_single" and "runes_single" in item_cat)
      ):
        cat_items.append((item_id, item))
  return cat_items


def upsert_user_to_db(user_obj, chat_id):
  if not user_obj:
    return
  user_id = getattr(user_obj, "id", chat_id)
  username = getattr(user_obj, "username", None)
  first_name = getattr(user_obj, "first_name", None)
  last_name = getattr(user_obj, "last_name", None)

  try:
    check_url = f"{SUPABASE_URL}/rest/v1/users?chat_id=eq.{chat_id}"
    check_res = requests.get(check_url, headers=HEADERS, timeout=8)
    is_new = check_res.status_code == 200 and not check_res.json()

    payload = {
        "chat_id": chat_id,
        "username": username,
        "first_name": first_name,
        "last_name": last_name,
        "last_seen": "now()",
    }

    if is_new:
      requests.post(
          f"{SUPABASE_URL}/rest/v1/users",
          headers=HEADERS,
          json=payload,
          timeout=8,
      )
      if int(user_id) != ADMIN_ID:
        who = format_customer_html(user_obj, chat_id)
        try:
          bot.send_message(
              ADMIN_ID,
              f"👤 <b>Новый вход в бота:</b> {who} (<code>{chat_id}</code>)",
              parse_mode="HTML",
          )
        except Exception as e:
          print(f"Ошибка уведомления о новом пользователе: {e}")
    else:
      requests.patch(check_url, headers=HEADERS, json=payload, timeout=8)
  except Exception as e:
    print(f"Ошибка сохранения пользователя: {e}")


def get_all_users():
  try:
    url = f"{SUPABASE_URL}/rest/v1/users?select=*"
    response = requests.get(url, headers=HEADERS, timeout=8)
    if response.status_code == 200:
      return response.json()
  except Exception as e:
    print(f"Ошибка получения пользователей: {e}")
  return []


def get_next_order_number():
  try:
    url = f"{SUPABASE_URL}/rest/v1/orders?select=order_id"
    response = requests.get(url, headers=HEADERS, timeout=8)
    if response.status_code == 200:
      rows = response.json()
      if rows and isinstance(rows, list) and len(rows) > 0:
        max_id = 0
        for row in rows:
          val = row.get("order_id")
          if val is not None:
            try:
              num = int(val)
              if num > max_id:
                max_id = num
            except ValueError:
              pass
        return max_id + 1
  except Exception as e:
    print(f"Ошибка получения номера заказа: {e}")
  return 1


def save_order_to_db(order_id, client_id, cart_items, total_price):
  try:
    url = f"{SUPABASE_URL}/rest/v1/orders"
    payload = {
        "order_id": order_id,
        "client_id": client_id,
        "items": json.dumps(cart_items, ensure_ascii=False),
        "total": total_price,
        "status": "new",
    }
    requests.post(url, headers=HEADERS, json=payload, timeout=8)
  except Exception as e:
    print(f"Ошибка сохранения заказа в БД: {e}")


def update_order_status_in_db(order_id, new_status):
  try:
    url = f"{SUPABASE_URL}/rest/v1/orders?order_id=eq.{order_id}"
    payload = {"status": new_status}
    requests.patch(url, headers=HEADERS, json=payload, timeout=8)
  except Exception as e:
    print(f"Ошибка обновления статуса заказа в БД: {e}")


def normalize_time_str(raw_text):
  if not raw_text:
    return None
  cleaned = raw_text.strip().replace(".", ":").replace("-", ":")
  m = re.match(r"^(\d{1,2}):(\d{2})$", cleaned)
  if not m:
    return None
  hours = int(m.group(1))
  minutes = int(m.group(2))
  if not (0 <= hours <= 23 and 0 <= minutes <= 59):
    return None
  return f"{hours:02d}:{minutes:02d}"


def load_autopost_schedules():
  global _fallback_schedules
  try:
    url = f"{SUPABASE_URL}/rest/v1/autopost_schedules?select=*"
    resp = requests.get(url, headers=HEADERS, timeout=8)
    if resp.status_code == 200:
      rows = resp.json()
      normalized = []
      for row in rows:
        t_str = normalize_time_str(str(row.get("time_str") or ""))
        if t_str:
          normalized.append({
              "id": str(row.get("id")),
              "time_str": t_str,
              "enabled": bool(row.get("enabled", True)),
          })
      normalized.sort(key=lambda r: r["time_str"])
      _fallback_schedules = normalized
      return normalized
  except Exception as e:
    print(f"Ошибка загрузки расписания автопостов: {e}")
  return sorted(_fallback_schedules, key=lambda r: r["time_str"])


def add_autopost_schedule(time_str):
  norm = normalize_time_str(time_str)
  if not norm:
    return False, "Неверный формат времени. Используй ЧЧ:ММ, например 18:30."

  existing = load_autopost_schedules()
  for row in existing:
    if row["time_str"] == norm:
      if not row["enabled"]:
        toggle_autopost_schedule(row["id"])
        return True, f"Время {norm} уже было в списке — включил его."
      return False, f"Будильник на {norm} уже добавлен."

  new_id = f"sched_{uuid.uuid4().hex[:8]}"
  payload = {"id": new_id, "time_str": norm, "enabled": True}
  try:
    url = f"{SUPABASE_URL}/rest/v1/autopost_schedules"
    resp = requests.post(url, headers=HEADERS, json=payload, timeout=8)
    if resp.status_code in [200, 201]:
      return True, f"Добавил автопост на {norm}."
  except Exception as e:
    print(f"Ошибка добавления расписания в БД: {e}")

  _fallback_schedules.append(payload)
  return True, f"Добавил автопост на {norm}."


def toggle_autopost_schedule(sched_id):
  schedules = load_autopost_schedules()
  target = next((s for s in schedules if s["id"] == sched_id), None)
  if not target:
    return False
  new_state = not target["enabled"]
  try:
    url = f"{SUPABASE_URL}/rest/v1/autopost_schedules?id=eq.{sched_id}"
    resp = requests.patch(
        url, headers=HEADERS, json={"enabled": new_state}, timeout=8
    )
    if resp.status_code in [200, 204]:
      return True
  except Exception as e:
    print(f"Ошибка переключения расписания: {e}")

  for s in _fallback_schedules:
    if s["id"] == sched_id:
      s["enabled"] = new_state
      return True
  return False


def delete_autopost_schedule(sched_id):
  global _fallback_schedules
  try:
    url = f"{SUPABASE_URL}/rest/v1/autopost_schedules?id=eq.{sched_id}"
    resp = requests.delete(url, headers=HEADERS, timeout=8)
    if resp.status_code in [200, 204]:
      _fallback_schedules = [
          s for s in _fallback_schedules if s["id"] != sched_id
      ]
      return True
  except Exception as e:
    print(f"Ошибка удаления расписания: {e}")

  before = len(_fallback_schedules)
  _fallback_schedules = [s for s in _fallback_schedules if s["id"] != sched_id]
  return len(_fallback_schedules) < before


def clear_user_states(chat_id):
  if chat_id in checkout_states:
    del checkout_states[chat_id]
  if chat_id in admin_states:
    del admin_states[chat_id]
  if chat_id in channel_publish_states:
    del channel_publish_states[chat_id]
  if chat_id in custom_builder_states:
    del custom_builder_states[chat_id]
  if chat_id in schedule_states:
    del schedule_states[chat_id]


def get_reply_markup(user_id):
  markup = telebot.types.ReplyKeyboardMarkup(
      resize_keyboard=True, is_persistent=True
  )
  markup.add(telebot.types.KeyboardButton("🕷 Запустить Храм Паука"))
  if user_id == ADMIN_ID:
    markup.add(
        telebot.types.KeyboardButton("➕ Добавить товар"),
        telebot.types.KeyboardButton("✏️ Редактировать товар"),
    )
    markup.add(telebot.types.KeyboardButton("🧩 Материалы и бусины"))
    markup.add(telebot.types.KeyboardButton("📢 В канал"))
    markup.add(telebot.types.KeyboardButton("⏰ Автопосты"))
    markup.add(telebot.types.KeyboardButton("👥 Пользователи"))
  return markup


def _build_edit_picker_ui(notice=None):
  products = load_products()
  if not products:
    kb = telebot.types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        telebot.types.InlineKeyboardButton(
            "🛍 В каталог", callback_data="catalog"
        ),
        telebot.types.InlineKeyboardButton(
            "❌ Закрыть", callback_data="cm_close"
        ),
    )
    return "В каталоге пока нет товаров.", kb

  ordered_ids = list(products.keys())[:30]
  lines = ["✏️ <b>Выбери товар для редактирования:</b>"]
  if notice:
    lines.append(f"\n<i>{escape_html(notice)}</i>")

  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  for p_id in ordered_ids:
    item = products[p_id]
    title = str(item.get("name") or f"#{p_id}")
    cat_name = CATEGORIES.get(item.get("category"), item.get("category") or "")
    price = item.get("price")
    price_part = f" — {price} ₽" if price is not None else ""
    cat_part = f" [{cat_name}]" if cat_name else ""
    markup.add(
        telebot.types.InlineKeyboardButton(
            f"✏️ {title}{price_part}{cat_part}"[:64],
            callback_data=f"edit_item_{p_id}",
        )
    )
  markup.add(
      telebot.types.InlineKeyboardButton("🛍 В каталог", callback_data="catalog"),
      telebot.types.InlineKeyboardButton("❌ Закрыть", callback_data="cm_close"),
  )
  return "\n".join(lines), markup


@bot.message_handler(
    func=lambda msg: msg.text == "✏️ Редактировать товар"
    and msg.from_user.id == ADMIN_ID
)
def handle_admin_edit_picker(message):
  chat_id = message.chat.id
  clear_user_states(chat_id)
  text, markup = _build_edit_picker_ui()
  bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)


def send_order_to_admin(order_id, chat_id, user_info, cart, total):
  customer_str = format_customer_html(user_info, chat_id)
  admin_text = (
      f"🔥 <b>Новый заказ №{order_id}!</b>\n"
      f"👤 Заказчик: {customer_str}\n\n"
      f"🛒 <b>Состав заказа:</b>\n"
  )
  for idx, item in enumerate(cart):
    item_name = escape_html(item.get("name", "Товар"))
    item_price = escape_html(item.get("price", 0))
    admin_text += f"{idx + 1}. {item_name} — {item_price} ₽\n"
    spec = item.get("custom_details")
    if spec:
      admin_text += f"   <i>{escape_html(spec)}</i>\n"
  admin_text += f"\n💰 <b>Итого:</b> {total} ₽"

  admin_markup = telebot.types.InlineKeyboardMarkup()
  admin_markup.add(
      telebot.types.InlineKeyboardButton(
          "✅ Заказ готов", callback_data=f"ready_{order_id}_{chat_id}"
      )
  )

  try:
    bot.send_message(
        ADMIN_ID, admin_text, parse_mode="HTML", reply_markup=admin_markup
    )
  except Exception as e:
    print(f"Ошибка отправки уведомления админу: {e}")


def build_catalog_manager_menu(notice=None):
  cat = load_custom_catalog(sync_remote=False)
  lines = ["🧩 <b>Материалы и бусины для кастомов</b>\n"]
  if notice:
    lines.append(f"<i>{escape_html(notice)}</i>\n")
  lines.append(f"• Цвета паракорда: <b>{len(cat['colors'])}</b>")
  lines.append(f"• Плетения: <b>{len(cat['weaves'])}</b>")
  lines.append(f"• Бусины: <b>{len(cat['beads'])}</b>")

  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🎨 Цвета паракорда", callback_data="cm_list_color"
      ),
      telebot.types.InlineKeyboardButton(
          "🕸 Плетения", callback_data="cm_list_weave"
      ),
      telebot.types.InlineKeyboardButton(
          "🔮 Бусины кастома", callback_data="cm_list_bead"
      ),
      telebot.types.InlineKeyboardButton("🛍 В каталог", callback_data="catalog"),
      telebot.types.InlineKeyboardButton(
          "❌ Закрыть", callback_data="cm_close"
      ),
  )
  return "\n".join(lines), markup


@bot.message_handler(
    func=lambda msg: msg.text in ("🧩 Материалы и бусины", "Бусины и материалы")
    and msg.from_user.id == ADMIN_ID
)
def handle_admin_custom_catalog(message):
  chat_id = message.chat.id
  clear_user_states(chat_id)
  text, markup = build_catalog_manager_menu()
  bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)


@bot.callback_query_handler(
    func=lambda call: call.data == "cm_close" and call.from_user.id == ADMIN_ID
)
def on_cm_close(call):
  bot.answer_callback_query(call.id, "Закрыто")
  clear_user_states(call.message.chat.id)
  kb = telebot.types.InlineKeyboardMarkup()
  kb.add(telebot.types.InlineKeyboardButton("🛍 В каталог", callback_data="catalog"))
  send_or_edit_admin_prompt(
      call.message.chat.id,
      call.message.message_id,
      "Меню материалов закрыто.",
      kb,
  )


@bot.callback_query_handler(
    func=lambda call: call.data == "cm_back" and call.from_user.id == ADMIN_ID
)
def on_cm_back(call):
  bot.answer_callback_query(call.id)
  clear_user_states(call.message.chat.id)
  text, markup = build_catalog_manager_menu()
  send_or_edit_admin_prompt(
      call.message.chat.id, call.message.message_id, text, markup
  )


def _format_cm_scope_label(entry):
  b = bool(entry.get("for_bracelet", True))
  l = bool(entry.get("for_lanyard", True))
  if b and l:
    return "Браслеты + Темляки/Брелоки"
  if b:
    return "Только браслеты"
  if l:
    return "Только темляки / брелоки"
  return "Скрыто"


def _build_cm_item_edit_ui(kind, idx, notice=None):
  cat = load_custom_catalog(sync_remote=False)
  bucket_map = {"color": "colors", "weave": "weaves", "bead": "beads"}
  items = cat[bucket_map[kind]]
  if idx < 0 or idx >= len(items):
    return None, None
  it = items[idx]
  name = it.get("name") or "Без названия"
  has_photo = "есть" if it.get("photo") else "нет"
  mat_txt = (
      escape_html(it.get("material"))
      if not is_empty_criterion(it.get("material"))
      else "<i>не задан</i>"
  )
  col_txt = (
      escape_html(it.get("color"))
      if not is_empty_criterion(it.get("color"))
      else "<i>не задан</i>"
  )
  variants = _parse_variants_raw(it.get("color_variants"))
  vars_txt = escape_html(", ".join(variants)) if variants else "<i>нет</i>"
  extra = int(it.get("extra_price") or 0)
  scope_txt = escape_html(_format_cm_scope_label(it))

  lines = [f"✏️ <b>Редактирование позиции:</b> {escape_html(name)}\n"]
  if notice:
    lines.append(f"<i>{escape_html(notice)}</i>\n")
  lines.append(f"🖼 Фото: <b>{has_photo}</b>")
  lines.append(f"🧵 Материал: {mat_txt}")
  lines.append(f"🎨 Цвет / отделка: {col_txt}")
  if kind == "bead":
    lines.append(f"🎛 Варианты цвета: {vars_txt}")
    lines.append(f"💵 Доплата в кастоме: <b>+{extra} ₽</b>")
    lines.append(f"📐 Доступность: <b>{scope_txt}</b>")

  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "📝 Название", callback_data=f"cm_ef_{kind}_{idx}_name"
      ),
      telebot.types.InlineKeyboardButton(
          "🖼 Фото", callback_data=f"cm_ef_{kind}_{idx}_photo"
      ),
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🧵 Материал", callback_data=f"cm_ef_{kind}_{idx}_material"
      ),
      telebot.types.InlineKeyboardButton(
          "🎨 Цвет/отделка", callback_data=f"cm_ef_{kind}_{idx}_color"
      ),
  )
  if kind == "bead":
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🎛 Варианты цвета", callback_data=f"cm_ef_{kind}_{idx}_variants"
        ),
        telebot.types.InlineKeyboardButton(
            "💵 Доплата", callback_data=f"cm_ef_{kind}_{idx}_extra"
        ),
    )
    markup.add(
        telebot.types.InlineKeyboardButton(
            "📐 Доступность", callback_data=f"cm_ef_{kind}_{idx}_scope"
        ),
        telebot.types.InlineKeyboardButton(
            "🛍 В «Бусины»", callback_data=f"cm_to_shop_{idx}"
        ),
    )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🔙 К списку", callback_data=f"cm_list_{kind}"
      ),
      telebot.types.InlineKeyboardButton("🛍 В каталог", callback_data="catalog"),
  )
  return "\n".join(lines), markup


def _render_cm_kind_list(chat_id, message_id, kind, notice=None):
  cat = load_custom_catalog(sync_remote=False)
  titles = {
      "color": "🎨 Цвета паракорда",
      "weave": "🕸 Плетения",
      "bead": "🔮 Бусины кастома",
  }
  bucket_map = {"color": "colors", "weave": "weaves", "bead": "beads"}
  items = cat[bucket_map[kind]]

  lines = [f"<b>{titles[kind]}</b>\n"]
  if notice:
    lines.append(f"<i>{escape_html(notice)}</i>\n")

  if not items:
    lines.append("Список пока пуст.")
  else:
    for idx, it in enumerate(items, 1):
      has_photo = "🖼" if it.get("photo") else "—"
      extra = it.get("extra_price") or 0
      extra_txt = f" (+{extra} ₽)" if extra > 0 else ""
      meta_parts = []
      if not is_empty_criterion(it.get("material")):
        meta_parts.append(str(it.get("material")).strip())
      if not is_empty_criterion(it.get("color")):
        meta_parts.append(str(it.get("color")).strip())
      variants = _parse_variants_raw(it.get("color_variants"))
      if len(variants) > 1:
        meta_parts.append("цвета: " + ", ".join(variants))
      elif len(variants) == 1:
        meta_parts.append("цвет: " + variants[0])
      if kind == "bead":
        meta_parts.append(_format_cm_scope_label(it))
      meta_txt = f" [{', '.join(meta_parts)}]" if meta_parts else ""
      lines.append(
          f"{idx}. {has_photo}"
          f" <b>{escape_html(it.get('name'))}</b>{extra_txt}{escape_html(meta_txt)}"
      )

  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "➕ Добавить", callback_data=f"cm_add_{kind}"
      ),
      telebot.types.InlineKeyboardButton("🔙 Назад", callback_data="cm_back"),
  )
  for idx, it in enumerate(items):
    label = str(it.get("name") or f"#{idx + 1}")[:18]
    row_btns = [
        telebot.types.InlineKeyboardButton(
            f"✏️ {label}", callback_data=f"cm_edit_{kind}_{idx}"
        ),
        telebot.types.InlineKeyboardButton(
            f"🗑 {label}", callback_data=f"cm_del_{kind}_{idx}"
        ),
    ]
    if kind == "bead":
      row_btns.append(
          telebot.types.InlineKeyboardButton(
              "🛍", callback_data=f"cm_to_shop_{idx}"
          )
      )
    markup.row(*row_btns)
  markup.add(
      telebot.types.InlineKeyboardButton("🛍 В каталог", callback_data="catalog")
  )

  send_or_edit_admin_prompt(chat_id, message_id, "\n".join(lines), markup)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("cm_edit_")
    and call.from_user.id == ADMIN_ID
)
def on_cm_edit_item(call):
  bot.answer_callback_query(call.id)
  rest = call.data.replace("cm_edit_", "", 1)
  parts = rest.split("_", 1)
  if len(parts) != 2 or not parts[1].isdigit():
    return
  kind, idx = parts[0], int(parts[1])
  text, markup = _build_cm_item_edit_ui(kind, idx)
  if not text:
    bot.send_message(call.message.chat.id, "❌ Позиция не найдена.")
    return
  send_or_edit_admin_prompt(
      call.message.chat.id, call.message.message_id, text, markup
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("cm_setscope_")
    and call.from_user.id == ADMIN_ID
)
def on_cm_set_scope_direct(call):
  bot.answer_callback_query(call.id, "Сохранено")
  rest = call.data.replace("cm_setscope_", "", 1)
  parts = rest.split("_")
  if len(parts) < 3 or not parts[1].isdigit():
    return
  kind, idx = parts[0], int(parts[1])
  mode = "_".join(parts[2:])
  updates = {}
  if mode == "both":
    updates = {"for_bracelet": True, "for_lanyard": True}
  elif mode == "bracelet":
    updates = {"for_bracelet": True, "for_lanyard": False}
  elif mode == "lanyard":
    updates = {"for_bracelet": False, "for_lanyard": True}
  else:
    return
  admin_states.pop(call.message.chat.id, None)
  update_custom_catalog_entry(kind, idx, updates)
  text, markup = _build_cm_item_edit_ui(
      kind, idx, notice="Доступность обновлена"
  )
  if text:
    send_or_edit_admin_prompt(
        call.message.chat.id, call.message.message_id, text, markup
    )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("cm_ef_")
    and call.from_user.id == ADMIN_ID
)
def on_cm_edit_field_start(call):
  bot.answer_callback_query(call.id)
  rest = call.data.replace("cm_ef_", "", 1)
  parts = rest.split("_")
  if len(parts) < 3 or not parts[1].isdigit():
    return
  kind, idx = parts[0], int(parts[1])
  field = "_".join(parts[2:])
  chat_id = call.message.chat.id

  if field == "scope":
    kb = telebot.types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        telebot.types.InlineKeyboardButton(
            "🪢 Браслеты + Темляки/Брелоки",
            callback_data=f"cm_setscope_{kind}_{idx}_both",
        ),
        telebot.types.InlineKeyboardButton(
            "⌚ Только браслеты",
            callback_data=f"cm_setscope_{kind}_{idx}_bracelet",
        ),
        telebot.types.InlineKeyboardButton(
            "🔪 Только темляки / брелоки",
            callback_data=f"cm_setscope_{kind}_{idx}_lanyard",
        ),
        telebot.types.InlineKeyboardButton(
            "🔙 Назад", callback_data=f"cm_edit_{kind}_{idx}"
        ),
    )
    send_or_edit_admin_prompt(
        chat_id,
        call.message.message_id,
        "📐 Выбери доступность бусины в конструкторах:",
        kb,
    )
    return

  admin_states[chat_id] = {
      "step": "cm_edit_save",
      "cm_kind": kind,
      "cm_idx": idx,
      "cm_field": field,
      "msg_id": call.message.message_id,
  }
  prompts = {
      "name": "✍️ Введи новое <b>название</b>:",
      "photo": "📸 Пришли <b>новое фото</b> или нажми «⏭ Пропустить»:",
      "material": "🧵 Введи новый <b>материал</b> или нажми «⏭ Пропустить»:",
      "color": "🎨 Введи новый <b>цвет / отделку</b> или нажми «⏭ Пропустить»:",
      "variants": (
          "🎛 Введи <b>базовые цвета</b> через запятую (например:"
          " <code>Черный, Песочный, Красный, Сиреневый, Желтый, Серый</code>)"
          " — или нажми «⏭ Пропустить»:"
      ),
      "extra": (
          "💵 Введи <b>доплату в кастоме</b> (число, например <code>0</code>"
          " или <code>200</code>) или нажми «⏭ Пропустить»:"
      ),
  }
  kb = telebot.types.InlineKeyboardMarkup(row_width=1)
  if field != "name":
    kb.add(
        telebot.types.InlineKeyboardButton(
            "⏭ Пропустить / очистить",
            callback_data=f"cm_efclear_{kind}_{idx}_{field}",
        )
    )
  kb.add(
      telebot.types.InlineKeyboardButton(
          "🔙 Назад", callback_data=f"cm_edit_{kind}_{idx}"
      )
  )
  send_or_edit_admin_prompt(
      chat_id,
      call.message.message_id,
      prompts.get(field, "✍️ Введи новое значение:"),
      kb,
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("cm_efclear_")
    and call.from_user.id == ADMIN_ID
)
def on_cm_edit_field_clear(call):
  bot.answer_callback_query(call.id, "Очищено")
  rest = call.data.replace("cm_efclear_", "", 1)
  parts = rest.split("_")
  if len(parts) < 3 or not parts[1].isdigit():
    return
  kind, idx = parts[0], int(parts[1])
  field = "_".join(parts[2:])
  admin_states.pop(call.message.chat.id, None)

  updates = {}
  if field == "photo":
    updates["photo"] = None
  elif field == "material":
    updates["material"] = None
  elif field == "color":
    updates["color"] = None
  elif field == "variants":
    updates["color_variants"] = []
  elif field == "extra":
    updates["extra_price"] = 0

  update_custom_catalog_entry(kind, idx, updates)
  text, markup = _build_cm_item_edit_ui(kind, idx, notice="Поле очищено")
  if text:
    send_or_edit_admin_prompt(
        call.message.chat.id, call.message.message_id, text, markup
    )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("cm_list_")
    and call.from_user.id == ADMIN_ID
)
def on_cm_list(call):
  bot.answer_callback_query(call.id)
  kind = call.data.replace("cm_list_", "", 1)
  if kind in ("color", "weave", "bead"):
    _render_cm_kind_list(call.message.chat.id, call.message.message_id, kind)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("cm_del_")
    and call.from_user.id == ADMIN_ID
)
def on_cm_del(call):
  rest = call.data.replace("cm_del_", "", 1)
  parts = rest.split("_", 1)
  if len(parts) != 2 or not parts[1].isdigit():
    bot.answer_callback_query(call.id, "Ошибка")
    return
  kind, idx = parts[0], int(parts[1])
  ok = delete_custom_catalog_entry(kind, idx)
  bot.answer_callback_query(call.id, "Удалено" if ok else "Не найдено")
  _render_cm_kind_list(
      call.message.chat.id,
      call.message.message_id,
      kind,
      notice="Позиция удалена" if ok else None,
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("cm_to_shop_")
    and call.from_user.id == ADMIN_ID
)
def on_cm_bead_to_shop_prompt(call):
  bot.answer_callback_query(call.id)
  idx_str = call.data.replace("cm_to_shop_", "", 1)
  if not idx_str.isdigit():
    return
  idx = int(idx_str)
  cat = load_custom_catalog(sync_remote=False)
  beads = cat["beads"]
  if idx < 0 or idx >= len(beads):
    bot.send_message(call.message.chat.id, "❌ Бусина не найдена.")
    return
  bead = beads[idx]
  chat_id = call.message.chat.id
  admin_states[chat_id] = {
      "step": "cm_existing_bead_shop_price",
      "cm_idx": idx,
      "msg_id": call.message.message_id,
  }
  send_or_edit_admin_prompt(
      chat_id,
      call.message.message_id,
      f"🛍 Добавление бусины <b>{escape_html(bead.get('name'))}</b> в"
      " категорию <b>«Бусины, фигурки»</b>.\n\n"
      "Введи <b>цену для витрины</b> (число, например <code>450</code>) или"
      " нажми «⏭ Пропустить»:",
      _skip_markup(f"cm_skip_existing_shop_{idx}"),
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("cm_skip_existing_shop_")
    and call.from_user.id == ADMIN_ID
)
def on_cm_skip_existing_shop(call):
  bot.answer_callback_query(call.id, "Пропущено")
  idx_str = call.data.replace("cm_skip_existing_shop_", "", 1)
  admin_states.pop(call.message.chat.id, None)
  idx = int(idx_str) if idx_str.isdigit() else 0
  _render_cm_kind_list(
      call.message.chat.id,
      call.message.message_id,
      "bead",
      notice="Добавление в витрину пропущено",
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("cm_add_")
    and call.from_user.id == ADMIN_ID
)
def on_cm_add(call):
  bot.answer_callback_query(call.id)
  kind = call.data.replace("cm_add_", "", 1)
  if kind not in ("color", "weave", "bead"):
    return
  _start_cm_add_flow(call.message.chat.id, kind, call.message.message_id)


def _start_cm_add_flow(chat_id, kind, message_id=None):
  admin_states[chat_id] = {
      "step": "cm_name",
      "cm_kind": kind,
      "msg_id": message_id,
      "data": {
          "material": None,
          "color": None,
          "color_variants": [],
          "extra_price": 0,
          "shop_price": None,
          "add_to_shop": False,
          "for_bracelet": True,
          "for_lanyard": True,
          "photo": None,
      },
  }
  prompts = {
      "color": (
          "✍️ Введи <b>название цвета паракорда</b> (например: <code>Хаки</code>):"
      ),
      "weave": (
          "✍️ Введи <b>название плетения</b> (например: <code>Змеиный"
          " узел</code>):"
      ),
      "bead": (
          "✍️ Введи <b>название бусины для кастома</b> (например:"
          " <code>Череп самурая</code>):"
      ),
  }
  send_or_edit_admin_prompt(chat_id, message_id, prompts[kind])


def _prompt_cm_photo(chat_id):
  st = admin_states.get(chat_id)
  if not st:
    return
  st["step"] = "cm_photo"
  bot.send_message(
      chat_id,
      "📸 Пришли <b>фотографию</b> или нажми «⏭ Пропустить»:",
      parse_mode="HTML",
      reply_markup=_skip_markup("cm_skip_photo"),
  )


def _prompt_cm_material(chat_id):
  st = admin_states.get(chat_id)
  if not st:
    return
  st["step"] = "cm_material"
  bot.send_message(
      chat_id,
      "🧵 Введи <b>материал</b> (например: <code>Латунь</code>,"
      " <code>Серебро</code>) или нажми «⏭ Пропустить»:",
      parse_mode="HTML",
      reply_markup=_skip_markup("cm_skip_material"),
  )


def _prompt_cm_color(chat_id):
  st = admin_states.get(chat_id)
  if not st:
    return
  st["step"] = "cm_color"
  bot.send_message(
      chat_id,
      "🎨 Введи <b>цвет / отделку</b> (например: <code>Античная бронза</code>,"
      " <code>Чернение</code>) или нажми «⏭ Пропустить»:",
      parse_mode="HTML",
      reply_markup=_skip_markup("cm_skip_color"),
  )


def _prompt_cm_variants(chat_id):
  st = admin_states.get(chat_id)
  if not st:
    return
  st["step"] = "cm_variants"
  bot.send_message(
      chat_id,
      "🎛 Введи <b>базовые цвета</b> через запятую (например:"
      " <code>Черный, Песочный, Красный, Сиреневый, Желтый, Серый</code>)"
      " или нажми «⏭ Пропустить»:",
      parse_mode="HTML",
      reply_markup=_skip_markup("cm_skip_variants"),
  )


def _prompt_cm_extra_price(chat_id):
  st = admin_states.get(chat_id)
  if not st:
    return
  st["step"] = "cm_extra_price"
  bot.send_message(
      chat_id,
      "💵 Введи <b>доплату за бусину в кастоме</b> (число, например"
      " <code>0</code> или <code>250</code>) или нажми «⏭ Пропустить»:",
      parse_mode="HTML",
      reply_markup=_skip_markup("cm_skip_extra"),
  )


def _prompt_cm_scope(chat_id):
  st = admin_states.get(chat_id)
  if not st:
    return
  st["step"] = "cm_scope"
  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🪢 Браслеты + Темляки/Брелоки", callback_data="cm_scope_both"
      ),
      telebot.types.InlineKeyboardButton(
          "⌚ Только браслеты", callback_data="cm_scope_bracelet"
      ),
      telebot.types.InlineKeyboardButton(
          "🔪 Только темляки / брелоки", callback_data="cm_scope_lanyard"
      ),
      telebot.types.InlineKeyboardButton(
          "⏭ Пропустить (оба варианта)", callback_data="cm_skip_scope"
      ),
  )
  bot.send_message(
      chat_id,
      "Где доступна эта бусина в конструкторах кастома?",
      reply_markup=markup,
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("cm_skip_")
    and not call.data.startswith("cm_skip_existing_shop_")
    and not call.data.startswith("cm_skip_shopprice")
    and call.from_user.id == ADMIN_ID
)
def on_cm_skip(call):
  bot.answer_callback_query(call.id, "Пропущено")
  chat_id = call.message.chat.id
  st = admin_states.get(chat_id)
  if not st:
    return
  kind = st.get("cm_kind")
  what = call.data.replace("cm_skip_", "", 1)

  if what == "photo" and st.get("step") == "cm_photo":
    st["data"]["photo"] = None
    if kind == "bead":
      _prompt_cm_material(chat_id)
    else:
      _finalize_cm_entry(
          chat_id, add_to_shop=False, message_id=call.message.message_id
      )
  elif what == "material" and st.get("step") == "cm_material":
    st["data"]["material"] = None
    _prompt_cm_color(chat_id)
  elif what == "color" and st.get("step") == "cm_color":
    st["data"]["color"] = None
    if kind == "bead":
      _prompt_cm_variants(chat_id)
    else:
      _finalize_cm_entry(
          chat_id, add_to_shop=False, message_id=call.message.message_id
      )
  elif what == "variants" and st.get("step") == "cm_variants":
    st["data"]["color_variants"] = []
    _prompt_cm_extra_price(chat_id)
  elif what == "extra" and st.get("step") == "cm_extra_price":
    st["data"]["extra_price"] = 0
    _ask_cm_add_to_beads_category(chat_id, call.message.message_id)
  elif what == "scope" and st.get("step") == "cm_scope":
    st["data"]["for_bracelet"] = True
    st["data"]["for_lanyard"] = True
    _finalize_cm_entry(
        chat_id,
        add_to_shop=bool(st["data"].get("add_to_shop")),
        shop_price=st["data"].get("shop_price"),
        message_id=call.message.message_id,
    )


@bot.callback_query_handler(
    func=lambda call: call.data == "cm_scope_both"
    and call.from_user.id == ADMIN_ID
)
def on_cm_scope_both(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  st = admin_states.get(chat_id)
  if not st:
    return
  st["data"]["for_bracelet"] = True
  st["data"]["for_lanyard"] = True
  _finalize_cm_entry(
      chat_id,
      add_to_shop=bool(st["data"].get("add_to_shop")),
      shop_price=st["data"].get("shop_price"),
      message_id=call.message.message_id,
  )


@bot.callback_query_handler(
    func=lambda call: call.data == "cm_scope_bracelet"
    and call.from_user.id == ADMIN_ID
)
def on_cm_scope_bracelet(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  st = admin_states.get(chat_id)
  if not st:
    return
  st["data"]["for_bracelet"] = True
  st["data"]["for_lanyard"] = False
  _finalize_cm_entry(
      chat_id,
      add_to_shop=bool(st["data"].get("add_to_shop")),
      shop_price=st["data"].get("shop_price"),
      message_id=call.message.message_id,
  )


@bot.callback_query_handler(
    func=lambda call: call.data == "cm_scope_lanyard"
    and call.from_user.id == ADMIN_ID
)
def on_cm_scope_lanyard(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  st = admin_states.get(chat_id)
  if not st:
    return
  st["data"]["for_bracelet"] = False
  st["data"]["for_lanyard"] = True
  _finalize_cm_entry(
      chat_id,
      add_to_shop=bool(st["data"].get("add_to_shop")),
      shop_price=st["data"].get("shop_price"),
      message_id=call.message.message_id,
  )


def _ask_cm_add_to_beads_category(chat_id, message_id=None):
  st = admin_states.get(chat_id)
  if not st:
    return
  st["step"] = "cm_ask_shop_bead"
  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "➕ Добавить в категорию «Бусины, фигурки»",
          callback_data="cm_shop_bead_yes",
      ),
      telebot.types.InlineKeyboardButton(
          "🧩 Оставить только в кастоме", callback_data="cm_shop_bead_no"
      ),
  )
  bot.send_message(
      chat_id,
      "Бусина сохранится в разделе <b>«Материалы и бусины»</b> (только для"
      " кастома).\n\nДобавить её также в категорию <b>«Бусины,"
      " фигурки»</b>?",
      parse_mode="HTML",
      reply_markup=markup,
  )


def _finalize_cm_entry(chat_id, add_to_shop=False, shop_price=0, message_id=None):
  lock_key = (chat_id, "cm_finalize")
  if lock_key in _cm_saving_locks:
    return
  _cm_saving_locks.add(lock_key)

  try:
    st = admin_states.pop(chat_id, None)
    if not st:
      bot.send_message(chat_id, "⚠️ Состояние уже завершено.")
      return

    kind = st.get("cm_kind") or "bead"
    d = st.get("data") or {}
    entry_name = d.get("name") or "Без названия"

    entry = {
        "id": f"{kind}_{uuid.uuid4().hex[:8]}",
        "name": entry_name,
        "photo": d.get("photo"),
        "extra_price": int(d.get("extra_price") or 0),
        "shop_price": shop_price if add_to_shop else None,
        "material": d.get("material"),
        "color": d.get("color"),
        "color_variants": d.get("color_variants") or [],
        "for_bracelet": bool(d.get("for_bracelet", True)),
        "for_lanyard": bool(d.get("for_lanyard", True)),
    }
    save_custom_catalog_entry(kind, entry)

    extra_msg = ""
    if kind == "bead" and add_to_shop:
      ok, err_or_id = add_bead_to_main_beads_category(
          name=entry_name,
          photo_id=d.get("photo"),
          price=shop_price,
          material=d.get("material"),
          color=d.get("color"),
          color_variants=d.get("color_variants"),
      )
      if ok:
        price_lbl = f" ({shop_price} ₽)" if shop_price is not None else ""
        extra_msg = f" + добавлена в «Бусины, фигурки»{price_lbl}"
      else:
        extra_msg = f" (ошибка добавления в каталог: {err_or_id})"

    text, markup = build_catalog_manager_menu(
        notice=f"Сохранено в кастом: {entry_name}{extra_msg}"
    )
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)
  except Exception as e:
    print(f"Ошибка в _finalize_cm_entry: {e}")
    try:
      bot.send_message(
          chat_id,
          f"❌ Ошибка при сохранении: <code>{escape_html(e)}</code>",
          parse_mode="HTML",
      )
    except Exception:
      pass
  finally:
    _cm_saving_locks.discard(lock_key)


@bot.callback_query_handler(
    func=lambda call: call.data == "cm_shop_bead_no"
    and call.from_user.id == ADMIN_ID
)
def on_cm_shop_bead_no(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  st = admin_states.get(chat_id)
  if not st:
    bot.send_message(
        chat_id,
        "⚠️ Сессия добавления устарела. Нажми «🧩 Материалы и бусины».",
    )
    return
  st["data"]["add_to_shop"] = False
  st["data"]["shop_price"] = None
  _prompt_cm_scope(chat_id)


@bot.callback_query_handler(
    func=lambda call: call.data == "cm_shop_bead_yes"
    and call.from_user.id == ADMIN_ID
)
def on_cm_shop_bead_yes(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  st = admin_states.get(chat_id)
  if not st:
    bot.send_message(
        chat_id,
        "⚠️ Сессия добавления устарела. Нажми «🧩 Материалы и бусины».",
    )
    return
  st["data"]["add_to_shop"] = True
  st["step"] = "cm_shop_price"
  bot.send_message(
      chat_id,
      "💵 Введи <b>цену бусины для категории «Бусины, фигурки»</b> (число,"
      " например: <code>450</code>) или нажми «⏭ Пропустить»:",
      parse_mode="HTML",
      reply_markup=_skip_markup("cm_skip_shopprice"),
  )


@bot.callback_query_handler(
    func=lambda call: call.data == "cm_skip_shopprice"
    and call.from_user.id == ADMIN_ID
)
def on_cm_skip_shopprice(call):
  bot.answer_callback_query(call.id, "Пропущено")
  chat_id = call.message.chat.id
  st = admin_states.get(chat_id)
  if not st:
    bot.send_message(
        chat_id,
        "⚠️ Сессия добавления устарела. Нажми «🧩 Материалы и бусины».",
    )
    return
  st["data"]["add_to_shop"] = True
  st["data"]["shop_price"] = None
  _prompt_cm_scope(chat_id)


@bot.message_handler(
    func=lambda msg: msg.chat.id in admin_states
    and admin_states[msg.chat.id].get("step") == "cm_shop_price"
    and msg.from_user.id == ADMIN_ID,
)
def handle_cm_shop_price_input(message):
  chat_id = message.chat.id
  st = admin_states.get(chat_id)
  if not st:
    return
  raw = (message.text or "").strip().replace("₽", "").replace(" ", "")
  if raw.lower() in ("/cancel", "отмена"):
    clear_user_states(chat_id)
    bot.send_message(chat_id, "Действие отменено.")
    return

  if is_empty_criterion(raw):
    price_val = None
  else:
    try:
      price_val = int(raw)
      if price_val < 0:
        raise ValueError()
    except ValueError:
      bot.send_message(
          chat_id,
          "❌ Введи число (например <code>450</code>) или нажми"
          " «⏭ Пропустить»:",
          parse_mode="HTML",
          reply_markup=_skip_markup("cm_skip_shopprice"),
      )
      return

  st["data"]["add_to_shop"] = True
  st["data"]["shop_price"] = price_val
  _prompt_cm_scope(chat_id)


@bot.message_handler(
    content_types=["photo", "text"],
    func=lambda msg: msg.chat.id in admin_states
    and str(admin_states[msg.chat.id].get("step", "")).startswith("cm_")
    and admin_states[msg.chat.id].get("step") != "cm_shop_price"
    and msg.from_user.id == ADMIN_ID,
)
def handle_cm_steps_text_or_photo(message):
  chat_id = message.chat.id
  st = admin_states.get(chat_id)
  if not st:
    return
  step = st.get("step")
  kind = st.get("cm_kind")

  if message.text and message.text.strip().lower() in ("/cancel", "отмена"):
    clear_user_states(chat_id)
    bot.send_message(chat_id, "Действие отменено.")
    return

  if step == "cm_edit_save":
    idx = st.get("cm_idx", 0)
    field = st.get("cm_field")
    updates = {}

    if field == "photo":
      if message.photo:
        updates["photo"] = message.photo[-1].file_id
      elif message.text and is_empty_criterion(message.text):
        updates["photo"] = None
      else:
        bot.send_message(
            chat_id, "❌ Пришли фото или нажми «⏭ Пропустить / очистить»."
        )
        return
    else:
      raw = (message.text or "").strip()
      if not raw:
        bot.send_message(chat_id, "❌ Значение не может быть пустым.")
        return
      if field == "name":
        updates["name"] = raw
      elif field == "material":
        updates["material"] = None if is_empty_criterion(raw) else raw
      elif field == "color":
        updates["color"] = None if is_empty_criterion(raw) else raw
      elif field == "variants":
        updates["color_variants"] = (
            [] if is_empty_criterion(raw) else _parse_variants_raw(raw)
        )
      elif field == "extra":
        cleaned = raw.replace("₽", "").replace(" ", "")
        if is_empty_criterion(cleaned):
          updates["extra_price"] = 0
        else:
          try:
            updates["extra_price"] = max(0, int(cleaned))
          except ValueError:
            bot.send_message(
                chat_id,
                "❌ Введи число, например <code>0</code> или <code>200</code>:",
                parse_mode="HTML",
            )
            return

    admin_states.pop(chat_id, None)
    update_custom_catalog_entry(kind, idx, updates)
    text, markup = _build_cm_item_edit_ui(kind, idx, notice="Сохранено")
    if text:
      bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)
    return

  if step == "cm_existing_bead_shop_price":
    idx = st.get("cm_idx", 0)
    raw = (message.text or "").strip().replace("₽", "").replace(" ", "")
    if is_empty_criterion(raw):
      price_val = None
    else:
      try:
        price_val = int(raw)
        if price_val < 0:
          raise ValueError()
      except ValueError:
        bot.send_message(
            chat_id,
            "❌ Введи число (например <code>450</code>) или нажми"
            " «⏭ Пропустить»:",
            parse_mode="HTML",
            reply_markup=_skip_markup(f"cm_skip_existing_shop_{idx}"),
        )
        return
    cat = load_custom_catalog(sync_remote=False)
    beads = cat["beads"]
    admin_states.pop(chat_id, None)
    if 0 <= idx < len(beads):
      b = beads[idx]
      ok, err_txt = add_bead_to_main_beads_category(
          name=b.get("name"),
          photo_id=b.get("photo"),
          price=price_val,
          material=b.get("material"),
          color=b.get("color"),
          color_variants=b.get("color_variants"),
      )
      notice = (
          f"✅ Бусина «{b.get('name')}» добавлена в «Бусины, фигурки»"
          if ok
          else f"❌ Ошибка добавления в категорию «Бусины, фигурки»: {err_txt}"
      )
      bot.send_message(chat_id, notice)
    return

  if step == "cm_name":
    val = (message.text or "").strip()
    if not val:
      bot.send_message(chat_id, "❌ Введи название текстом.")
      return
    st["data"]["name"] = val
    _prompt_cm_photo(chat_id)

  elif step == "cm_photo":
    if message.photo:
      st["data"]["photo"] = message.photo[-1].file_id
    elif message.text and is_empty_criterion(message.text):
      st["data"]["photo"] = None
    else:
      bot.send_message(
          chat_id,
          "❌ Пришли фото или нажми «⏭ Пропустить».",
          parse_mode="HTML",
          reply_markup=_skip_markup("cm_skip_photo"),
      )
      return

    if kind == "bead":
      _prompt_cm_material(chat_id)
    else:
      _finalize_cm_entry(chat_id, add_to_shop=False)

  elif step == "cm_material":
    raw = (message.text or "").strip()
    st["data"]["material"] = None if is_empty_criterion(raw) else raw
    _prompt_cm_color(chat_id)

  elif step == "cm_color":
    raw = (message.text or "").strip()
    st["data"]["color"] = None if is_empty_criterion(raw) else raw
    if kind == "bead":
      _prompt_cm_variants(chat_id)
    else:
      _finalize_cm_entry(chat_id, add_to_shop=False)

  elif step == "cm_variants":
    raw = (message.text or "").strip()
    st["data"]["color_variants"] = (
        [] if is_empty_criterion(raw) else _parse_variants_raw(raw)
    )
    _prompt_cm_extra_price(chat_id)

  elif step == "cm_extra_price":
    raw = (message.text or "").strip().replace("₽", "").replace(" ", "")
    if is_empty_criterion(raw):
      st["data"]["extra_price"] = 0
      _ask_cm_add_to_beads_category(chat_id)
      return
    try:
      st["data"]["extra_price"] = max(0, int(raw))
    except ValueError:
      bot.send_message(
          chat_id,
          "❌ Введи число (например <code>0</code> или <code>200</code>) или"
          " нажми «⏭ Пропустить»:",
          parse_mode="HTML",
          reply_markup=_skip_markup("cm_skip_extra"),
      )
      return
    _ask_cm_add_to_beads_category(chat_id)


def _with_catalog_btn(reply_markup=None):
  kb = (
      reply_markup
      if reply_markup is not None
      else telebot.types.InlineKeyboardMarkup()
  )
  for row in kb.keyboard:
    for btn in row:
      if getattr(btn, "callback_data", None) == "catalog":
        return kb
  kb.add(telebot.types.InlineKeyboardButton("🛍 В каталог", callback_data="catalog"))
  return kb


def _send_or_edit_custom(chat_id, message_id, text, reply_markup=None):
  kb = _with_catalog_btn(reply_markup)
  try:
    bot.edit_message_text(
        text, chat_id, message_id, parse_mode="HTML", reply_markup=kb
    )
  except Exception:
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=kb)


def _send_visual_guide(chat_id, title, photo_id):
  if photo_id:
    try:
      bot.send_photo(
          chat_id,
          photo_id,
          caption=f"🖼 <b>Наглядный пример:</b> {escape_html(title)}",
          parse_mode="HTML",
      )
      return
    except Exception:
      pass
  bot.send_message(
      chat_id,
      f"ℹ️ Для позиции «<b>{escape_html(title)}</b>» фото-пример пока не"
      " загружен.",
      parse_mode="HTML",
  )


def _start_paracord_builder(chat_id, mode, message_id=None):
  custom_builder_states[chat_id] = {
      "mode": mode,
      "step": "thickness",
      "data": {},
  }
  title = (
      "🪢 <b>Кастомный браслет из паракорда</b>"
      if mode == "bracelet_paracord"
      else "🔪 <b>Кастомный брелок / темляк</b>"
  )
  back_cb = (
      "custom_bracelet" if mode == "bracelet_paracord" else "custom_lanyard"
  )
  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  for label, val in DEFAULT_PARACORD_THICKNESS_OPTIONS:
    markup.add(
        telebot.types.InlineKeyboardButton(
            label, callback_data=f"cb_thick_{val}"
        )
    )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "✍️ Своя толщина", callback_data="cb_cust_thick"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton("🔙 Назад", callback_data=back_cb)
  )
  _send_or_edit_custom(
      chat_id,
      message_id,
      f"{title}\n\nШаг 1: Выбери <b>толщину паракорда</b>:",
      markup,
  )


def _ask_color_step(chat_id, message_id=None):
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  state["step"] = "color"
  cat = load_custom_catalog(sync_remote=False)
  colors = cat["colors"]

  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  for idx, c in enumerate(colors):
    cname = c.get("name")
    icon = "🖼 " if c.get("photo") else ""
    markup.add(
        telebot.types.InlineKeyboardButton(
            f"{icon}{cname}", callback_data=f"cb_col_{idx}"
        )
    )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "✍️ Свой цвет / сочетание", callback_data="cb_cust_col"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton("❌ Отмена", callback_data="cb_cancel")
  )
  _send_or_edit_custom(
      chat_id,
      message_id,
      f"🪢 Толщина: <b>{escape_html(state['data'].get('thickness'))}</b>\n\n"
      "Выбери <b>цвет паракорда</b> (иконка 🖼 — есть фото-пример):",
      markup,
  )


def _ask_weave_step(chat_id, message_id=None):
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  state["step"] = "weave"
  cat = load_custom_catalog(sync_remote=False)
  weaves = cat["weaves"]

  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  for idx, w in enumerate(weaves):
    wname = w.get("name")
    icon = "🖼 " if w.get("photo") else ""
    markup.add(
        telebot.types.InlineKeyboardButton(
            f"{icon}{wname}", callback_data=f"cb_wv_{idx}"
        )
    )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "✍️ Другое плетение", callback_data="cb_cust_wv"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton("❌ Отмена", callback_data="cb_cancel")
  )
  _send_or_edit_custom(
      chat_id,
      message_id,
      f"🎨 Цвет: <b>{escape_html(state['data'].get('color'))}</b>\n\n"
      "Выбери <b>плетение</b>:",
      markup,
  )


def _get_filtered_beads(mode):
  cat = load_custom_catalog(sync_remote=False)
  is_bracelet = mode == "bracelet_paracord"
  filtered = []
  for idx, b in enumerate(cat["beads"]):
    allowed = (
        b.get("for_bracelet", True)
        if is_bracelet
        else b.get("for_lanyard", True)
    )
    if allowed:
      filtered.append((idx, b))
  return filtered


def _ask_bead_step(chat_id, message_id=None):
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  state["step"] = "bead"
  beads = _get_filtered_beads(state.get("mode"))

  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  for orig_idx, b in beads:
    bname = b.get("name")
    extra = int(b.get("extra_price") or 0)
    variants = _parse_variants_raw(b.get("color_variants"))
    icon = "🖼 " if b.get("photo") else ""
    var_tag = f" [🎨{len(variants)}]" if len(variants) > 1 else ""
    price_tag = f" (+{extra}₽)" if extra > 0 else ""
    markup.add(
        telebot.types.InlineKeyboardButton(
            f"{icon}{bname}{var_tag}{price_tag}",
            callback_data=f"cb_bd_{orig_idx}",
        )
    )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "✍️ Своя бусина / набор", callback_data="cb_cust_bd"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton("❌ Отмена", callback_data="cb_cancel")
  )
  _send_or_edit_custom(
      chat_id,
      message_id,
      f"🕸 Плетение: <b>{escape_html(state['data'].get('weave'))}</b>\n\n"
      "Выбери <b>бусину</b> (если цветов несколько — появится выбор цвета):",
      markup,
  )


def _ask_bead_variant_step(chat_id, orig_idx, bead_dict, message_id=None):
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  variants = _parse_variants_raw(bead_dict.get("color_variants"))
  if len(variants) <= 1:
    if len(variants) == 1:
      cur_bead = state["data"].get("bead") or "Бусина"
      state["data"]["bead"] = f"{cur_bead} [{variants[0]}]"
    _ask_clasp_or_mount_step(chat_id, message_id)
    return
  state["step"] = "bead_variant"
  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  for v_idx, v_name in enumerate(variants):
    markup.add(
        telebot.types.InlineKeyboardButton(
            f"🎨 {v_name}", callback_data=f"cb_bdv_{orig_idx}_{v_idx}"
        )
    )
  markup.add(
      telebot.types.InlineKeyboardButton("❌ Отмена", callback_data="cb_cancel")
  )
  _send_or_edit_custom(
      chat_id,
      message_id,
      f"🔮 Бусина: <b>{escape_html(bead_dict.get('name'))}</b>\n\n"
      "У этой бусины несколько цветовых решений — <b>выбери цвет</b>:",
      markup,
  )


def _ask_clasp_or_mount_step(chat_id, message_id=None):
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  mode = state.get("mode")
  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  if mode == "lanyard":
    state["step"] = "mount"
    for idx, (label, _) in enumerate(LANYARD_MOUNT_OPTIONS):
      markup.add(
          telebot.types.InlineKeyboardButton(label, callback_data=f"cb_mnt_{idx}")
      )
    markup.add(
        telebot.types.InlineKeyboardButton(
            "✍️ Своё крепление", callback_data="cb_cust_mnt"
        )
    )
    prompt = (
        f"🔮 Бусина: <b>{escape_html(state['data'].get('bead'))}</b>\n\n"
        "Выбери <b>крепление для брелока / темляка</b>:"
    )
  else:
    state["step"] = "clasp"
    for idx, (label, _) in enumerate(CLASP_OPTIONS):
      markup.add(
          telebot.types.InlineKeyboardButton(label, callback_data=f"cb_clp_{idx}")
      )
    markup.add(
        telebot.types.InlineKeyboardButton(
            "✍️ Своя застёжка", callback_data="cb_cust_clp"
        )
    )
    prompt = (
        f"🔮 Бусина: <b>{escape_html(state['data'].get('bead'))}</b>\n\n"
        "Выбери <b>застёжку</b>:"
    )

  markup.add(
      telebot.types.InlineKeyboardButton("❌ Отмена", callback_data="cb_cancel")
  )
  _send_or_edit_custom(chat_id, message_id, prompt, markup)


def _ask_wrist_or_note_step(chat_id, message_id=None):
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  mode = state.get("mode")
  markup = telebot.types.InlineKeyboardMarkup()
  markup.add(
      telebot.types.InlineKeyboardButton("❌ Отмена", callback_data="cb_cancel")
  )
  if mode == "lanyard":
    state["step"] = "lanyard_note"
    _send_or_edit_custom(
        chat_id,
        message_id,
        "📝 Укажи <b>длину или пожелания по темляку/брелоку</b> "
        "(например: <code>длина 12 см, под складной нож</code> или"
        " <code>стандарт</code>):",
        markup,
    )
  else:
    state["step"] = "wrist"
    _send_or_edit_custom(
        chat_id,
        message_id,
        "📏 Введи <b>размер запястья</b> (например: <code>18 см</code>):",
        markup,
    )


def _ask_elastic_colors(chat_id, message_id=None):
  custom_builder_states[chat_id] = {
      "mode": "bracelet_elastic",
      "step": "elastic_colors",
      "data": {},
  }
  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  for idx, (label, _) in enumerate(ELASTIC_BEAD_COLORS):
    markup.add(
        telebot.types.InlineKeyboardButton(label, callback_data=f"cb_elcol_{idx}")
    )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "✍️ Свои цвета бус", callback_data="cb_cust_elcol"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🔙 Назад к выбору основы", callback_data="custom_bracelet"
      )
  )
  _send_or_edit_custom(
      chat_id,
      message_id,
      "📿 <b>Кастомный браслет на эластичной резинке</b>\n\n"
      "Шаг 1/3: Выбери <b>цвет бус</b>:",
      markup,
  )


def _ask_elastic_pattern(chat_id, message_id=None):
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  state["step"] = "elastic_pattern"
  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  for idx, (label, _) in enumerate(ELASTIC_PATTERN_OPTIONS):
    markup.add(
        telebot.types.InlineKeyboardButton(label, callback_data=f"cb_elpat_{idx}")
    )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "✍️ Своя раскладка / детали", callback_data="cb_cust_elpat"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton("❌ Отмена", callback_data="cb_cancel")
  )
  _send_or_edit_custom(
      chat_id,
      message_id,
      f"📿 Бусы: <b>{escape_html(state['data'].get('elastic_colors'))}</b>\n\n"
      "Шаг 2/3: Как расположить бусы?",
      markup,
  )


def _save_custom_item_to_cart(chat_id, final_text):
  state = custom_builder_states.pop(chat_id, None)
  if not state:
    return
  mode = state.get("mode")
  d = state.get("data") or {}
  extra_price = int(d.get("bead_extra_price") or 0)

  if mode == "bracelet_elastic":
    el_colors = d.get("elastic_colors", "Бусы")
    el_pattern = d.get("elastic_pattern", "Стандарт")
    price = CUSTOM_BRACELET_PRICE + extra_price
    item_name = (
        f"Кастомный браслет на резинке ({el_colors}, {el_pattern}, запястье:"
        f" {final_text})"
    )
    details = (
        f"Основа: эластичная резинка | Бусы: {el_colors} | Раскладка:"
        f" {el_pattern} | Запястье: {final_text}"
    )
    cat_tag = "bracelets_custom"
    back_builder = "custom_bracelet"
  elif mode == "lanyard":
    thick = d.get("thickness", "4 мм")
    color = d.get("color", "По выбору")
    weave = d.get("weave", "Кобра")
    bead = d.get("bead", "Без бусин")
    mount = d.get("mount", "Петля на нож / молнию")
    price = CUSTOM_LANYARD_PRICE + extra_price
    item_name = (
        f"Кастомный темляк/брелок ({thick}, {color}, {weave}, {bead}, {mount},"
        f" {final_text})"
    )
    details = (
        f"Паракорд: {thick} | Цвет: {color} | Плетение: {weave} | Бусина:"
        f" {bead} | Крепление: {mount} | Детали: {final_text}"
    )
    cat_tag = "lanyards_custom"
    back_builder = "custom_lanyard"
  else:
    thick = d.get("thickness", "4 мм")
    color = d.get("color", "По выбору")
    weave = d.get("weave", "Кобра")
    bead = d.get("bead", "Без бусин")
    clasp = d.get("clasp", "Фастекс / пряжка")
    price = CUSTOM_BRACELET_PRICE + extra_price
    item_name = (
        f"Кастомный браслет ({thick}, {color}, {weave}, {bead}, {clasp},"
        f" запястье: {final_text})"
    )
    details = (
        f"Паракорд: {thick} | Цвет: {color} | Плетение: {weave} | Бусины:"
        f" {bead} | Застёжка: {clasp} | Запястье: {final_text}"
    )
    cat_tag = "bracelets_custom"
    back_builder = "custom_bracelet"

  cart_item = {
      "id": f"custom_{uuid.uuid4()}",
      "category": cat_tag,
      "name": item_name,
      "price": price,
      "material": details,
      "time": "2-4 дня",
      "custom_details": details,
  }
  user_carts.setdefault(chat_id, []).append(cart_item)

  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🛒 Перейти в корзину", callback_data="view_cart"
      ),
      telebot.types.InlineKeyboardButton(
          "🪡 Собрать ещё один кастом", callback_data=back_builder
      ),
      telebot.types.InlineKeyboardButton("🛍 В каталог", callback_data="catalog"),
  )
  bot.send_message(
      chat_id,
      f"✅ <b>Кастом добавлен в корзину!</b>\n"
      f"<code>{escape_html(details)}</code>\n"
      f"💵 Цена: <b>{price} ₽</b>",
      parse_mode="HTML",
      reply_markup=markup,
  )


@bot.callback_query_handler(func=lambda call: call.data == "custom_bracelet")
def open_custom_bracelet_menu(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  clear_user_states(chat_id)
  custom_builder_states[chat_id] = {"step": "choose_base", "data": {}}

  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🪢 Браслет из паракорда", callback_data="cb_base_paracord"
      ),
      telebot.types.InlineKeyboardButton(
          "📿 Браслет на эластичной резинке (бусы)",
          callback_data="cb_base_elastic",
      ),
      telebot.types.InlineKeyboardButton(
          "🔙 Назад к браслетам", callback_data="cat_bracelets_0"
      ),
  )
  _send_or_edit_custom(
      chat_id,
      call.message.message_id,
      "🪡 <b>Конструктор кастомного браслета</b>\n\n"
      "Выбери основу будущего браслета:",
      markup,
  )


@bot.callback_query_handler(func=lambda call: call.data == "custom_lanyard")
def open_custom_lanyard_menu(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  clear_user_states(chat_id)
  _start_paracord_builder(chat_id, "lanyard", call.message.message_id)


@bot.callback_query_handler(func=lambda call: call.data == "cb_cancel")
def on_cb_cancel(call):
  bot.answer_callback_query(call.id, "Отменено")
  chat_id = call.message.chat.id
  clear_user_states(chat_id)
  show_main_menu(chat_id, call.message.message_id, user_id=call.from_user.id)


@bot.callback_query_handler(func=lambda call: call.data == "cb_base_paracord")
def on_cb_base_paracord(call):
  bot.answer_callback_query(call.id)
  _start_paracord_builder(
      call.message.chat.id, "bracelet_paracord", call.message.message_id
  )


@bot.callback_query_handler(func=lambda call: call.data == "cb_base_elastic")
def on_cb_base_elastic(call):
  bot.answer_callback_query(call.id)
  _ask_elastic_colors(call.message.chat.id, call.message.message_id)


@bot.callback_query_handler(func=lambda call: call.data.startswith("cb_thick_"))
def on_cb_thick(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  state["data"]["thickness"] = call.data.replace("cb_thick_", "", 1)
  _ask_color_step(chat_id, call.message.message_id)


@bot.callback_query_handler(func=lambda call: call.data == "cb_cust_thick")
def on_cb_cust_thick(call):
  bot.answer_callback_query(call.id)
  state = custom_builder_states.get(call.message.chat.id)
  if not state:
    return
  state["step"] = "input_thickness"
  _send_or_edit_custom(
      call.message.chat.id,
      call.message.message_id,
      "✍️ Напиши <b>толщину паракорда</b> текстом (например: <code>4 мм</code>"
      " или <code>2 мм</code>):",
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cb_col_"))
def on_cb_col(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  idx_str = call.data.replace("cb_col_", "", 1)
  colors = load_custom_catalog(sync_remote=False)["colors"]
  if idx_str.isdigit() and int(idx_str) < len(colors):
    chosen = colors[int(idx_str)]
    state["data"]["color"] = chosen.get("name")
    if chosen.get("photo"):
      _send_visual_guide(chat_id, chosen.get("name"), chosen.get("photo"))
    _ask_weave_step(chat_id)


@bot.callback_query_handler(func=lambda call: call.data == "cb_cust_col")
def on_cb_cust_col(call):
  bot.answer_callback_query(call.id)
  state = custom_builder_states.get(call.message.chat.id)
  if not state:
    return
  state["step"] = "input_color"
  _send_or_edit_custom(
      call.message.chat.id,
      call.message.message_id,
      "✍️ Напиши <b>цвет паракорда</b> или сочетание цветов текстом:",
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cb_wv_"))
def on_cb_wv(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  idx_str = call.data.replace("cb_wv_", "", 1)
  weaves = load_custom_catalog(sync_remote=False)["weaves"]
  if idx_str.isdigit() and int(idx_str) < len(weaves):
    chosen = weaves[int(idx_str)]
    state["data"]["weave"] = chosen.get("name")
    if chosen.get("photo"):
      _send_visual_guide(chat_id, chosen.get("name"), chosen.get("photo"))
    _ask_bead_step(chat_id)


@bot.callback_query_handler(func=lambda call: call.data == "cb_cust_wv")
def on_cb_cust_wv(call):
  bot.answer_callback_query(call.id)
  state = custom_builder_states.get(call.message.chat.id)
  if not state:
    return
  state["step"] = "input_weave"
  _send_or_edit_custom(
      call.message.chat.id,
      call.message.message_id,
      "✍️ Напиши <b>название плетения</b> текстом:",
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cb_bd_"))
def on_cb_bd(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  idx_str = call.data.replace("cb_bd_", "", 1)
  beads = load_custom_catalog(sync_remote=False)["beads"]
  if idx_str.isdigit() and int(idx_str) < len(beads):
    orig_idx = int(idx_str)
    chosen = beads[orig_idx]
    parts = [chosen.get("name")]
    if not is_empty_criterion(chosen.get("material")):
      parts.append(str(chosen.get("material")).strip())
    if not is_empty_criterion(chosen.get("color")):
      parts.append(str(chosen.get("color")).strip())
    state["data"]["bead"] = ", ".join(p for p in parts if p)
    state["data"]["bead_extra_price"] = int(chosen.get("extra_price") or 0)
    if chosen.get("photo"):
      _send_visual_guide(chat_id, chosen.get("name"), chosen.get("photo"))
    variants = _parse_variants_raw(chosen.get("color_variants"))
    if len(variants) > 1:
      _ask_bead_variant_step(chat_id, orig_idx, chosen)
    else:
      if len(variants) == 1:
        state["data"]["bead"] = f"{state['data']['bead']} [{variants[0]}]"
      _ask_clasp_or_mount_step(chat_id)


@bot.callback_query_handler(func=lambda call: call.data.startswith("cb_bdv_"))
def on_cb_bdv(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  rest = call.data.replace("cb_bdv_", "", 1)
  parts = rest.split("_")
  if len(parts) != 2 or not (parts[0].isdigit() and parts[1].isdigit()):
    return
  orig_idx, v_idx = int(parts[0]), int(parts[1])
  beads = load_custom_catalog(sync_remote=False)["beads"]
  if orig_idx < len(beads):
    variants = _parse_variants_raw(beads[orig_idx].get("color_variants"))
    if v_idx < len(variants):
      chosen_v = variants[v_idx]
      cur_bead = state["data"].get("bead") or "Бусина"
      state["data"]["bead"] = f"{cur_bead} [{chosen_v}]"
  _ask_clasp_or_mount_step(chat_id, call.message.message_id)


@bot.callback_query_handler(func=lambda call: call.data == "cb_cust_bd")
def on_cb_cust_bd(call):
  bot.answer_callback_query(call.id)
  state = custom_builder_states.get(call.message.chat.id)
  if not state:
    return
  state["step"] = "input_bead"
  _send_or_edit_custom(
      call.message.chat.id,
      call.message.message_id,
      "✍️ Напиши <b>какую бусину или бусины</b> поставить (или «без бусин»):",
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cb_clp_"))
def on_cb_clp(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  idx_str = call.data.replace("cb_clp_", "", 1)
  if idx_str.isdigit() and int(idx_str) < len(CLASP_OPTIONS):
    state["data"]["clasp"] = CLASP_OPTIONS[int(idx_str)][1]
    _ask_wrist_or_note_step(chat_id, call.message.message_id)


@bot.callback_query_handler(func=lambda call: call.data == "cb_cust_clp")
def on_cb_cust_clp(call):
  bot.answer_callback_query(call.id)
  state = custom_builder_states.get(call.message.chat.id)
  if not state:
    return
  state["step"] = "input_clasp"
  _send_or_edit_custom(
      call.message.chat.id,
      call.message.message_id,
      "✍️ Напиши <b>вид застёжки</b> текстом:",
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cb_mnt_"))
def on_cb_mnt(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  idx_str = call.data.replace("cb_mnt_", "", 1)
  if idx_str.isdigit() and int(idx_str) < len(LANYARD_MOUNT_OPTIONS):
    state["data"]["mount"] = LANYARD_MOUNT_OPTIONS[int(idx_str)][1]
    _ask_wrist_or_note_step(chat_id, call.message.message_id)


@bot.callback_query_handler(func=lambda call: call.data == "cb_cust_mnt")
def on_cb_cust_mnt(call):
  bot.answer_callback_query(call.id)
  state = custom_builder_states.get(call.message.chat.id)
  if not state:
    return
  state["step"] = "input_mount"
  _send_or_edit_custom(
      call.message.chat.id,
      call.message.message_id,
      "✍️ Напиши <b>вид крепления</b> для темляка/брелока текстом:",
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cb_elcol_"))
def on_cb_elcol(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  idx_str = call.data.replace("cb_elcol_", "", 1)
  if idx_str.isdigit() and int(idx_str) < len(ELASTIC_BEAD_COLORS):
    state["data"]["elastic_colors"] = ELASTIC_BEAD_COLORS[int(idx_str)][1]
    _ask_elastic_pattern(chat_id, call.message.message_id)


@bot.callback_query_handler(func=lambda call: call.data == "cb_cust_elcol")
def on_cb_cust_elcol(call):
  bot.answer_callback_query(call.id)
  state = custom_builder_states.get(call.message.chat.id)
  if not state:
    return
  state["step"] = "input_elcol"
  _send_or_edit_custom(
      call.message.chat.id,
      call.message.message_id,
      "✍️ Напиши <b>цвета бус</b> для браслета на резинке текстом:",
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cb_elpat_"))
def on_cb_elpat(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  state = custom_builder_states.get(chat_id)
  if not state:
    return
  idx_str = call.data.replace("cb_elpat_", "", 1)
  if idx_str.isdigit() and int(idx_str) < len(ELASTIC_PATTERN_OPTIONS):
    state["data"]["elastic_pattern"] = ELASTIC_PATTERN_OPTIONS[int(idx_str)][1]
    _ask_wrist_or_note_step(chat_id, call.message.message_id)


@bot.callback_query_handler(func=lambda call: call.data == "cb_cust_elpat")
def on_cb_cust_elpat(call):
  bot.answer_callback_query(call.id)
  state = custom_builder_states.get(call.message.chat.id)
  if not state:
    return
  state["step"] = "input_elpat"
  _send_or_edit_custom(
      call.message.chat.id,
      call.message.message_id,
      "✍️ Напиши <b>пожелания по раскладке бус</b> текстом:",
  )


@bot.message_handler(func=lambda msg: msg.chat.id in custom_builder_states)
def process_custom_builder_text(message):
  chat_id = message.chat.id
  text = (message.text or "").strip()
  if not text:
    return
  if text == "🕷 Запустить Храм Паука" or text.startswith("/"):
    clear_user_states(chat_id)
    return

  state = custom_builder_states.get(chat_id)
  if not state:
    return
  step = state.get("step")

  if step == "input_thickness":
    state["data"]["thickness"] = text
    _ask_color_step(chat_id)
  elif step == "input_color":
    state["data"]["color"] = text
    _ask_weave_step(chat_id)
  elif step == "input_weave":
    state["data"]["weave"] = text
    _ask_bead_step(chat_id)
  elif step == "input_bead":
    state["data"]["bead"] = text
    _ask_clasp_or_mount_step(chat_id)
  elif step == "input_clasp":
    state["data"]["clasp"] = text
    _ask_wrist_or_note_step(chat_id)
  elif step == "input_mount":
    state["data"]["mount"] = text
    _ask_wrist_or_note_step(chat_id)
  elif step == "input_elcol":
    state["data"]["elastic_colors"] = text
    _ask_elastic_pattern(chat_id)
  elif step == "input_elpat":
    state["data"]["elastic_pattern"] = text
    _ask_wrist_or_note_step(chat_id)
  elif step in ("wrist", "lanyard_note"):
    _save_custom_item_to_cart(chat_id, text)


@bot.callback_query_handler(func=lambda call: call.data == "noop")
def handle_noop(call):
  bot.answer_callback_query(call.id, "Заказ уже выполнен")


@bot.message_handler(commands=["start"])
def send_welcome(message):
  chat_id = message.chat.id
  user_carts[chat_id] = []
  clear_user_states(chat_id)
  upsert_user_to_db(message.from_user, chat_id)
  show_main_menu(chat_id, user_id=message.from_user.id)


@bot.message_handler(func=lambda msg: msg.text == "🕷 Запустить Храм Паука")
def handle_reply_start(message):
  chat_id = message.chat.id
  user_carts[chat_id] = []
  clear_user_states(chat_id)
  upsert_user_to_db(message.from_user, chat_id)
  show_main_menu(chat_id, user_id=message.from_user.id)


@bot.message_handler(
    func=lambda msg: msg.text == "👥 Пользователи"
    and msg.from_user.id == ADMIN_ID
)
def handle_admin_users(message):
  chat_id = message.chat.id
  rows = get_all_users()
  if not rows:
    bot.send_message(chat_id, "Пользователей в базе пока нет.")
    return

  rows_sorted = sorted(
      rows,
      key=lambda r: str(r.get("last_seen") or ""),
      reverse=True,
  )
  recent = rows_sorted[:30]
  lines = [
      f"👥 <b>Пользователей в базе:</b> {len(rows)} (показаны последние"
      f" {len(recent)})\n"
  ]
  for idx, row in enumerate(recent, 1):
    lines.append(f"{idx}. {format_db_user_html(row)}")

  bot.send_message(
      chat_id,
      "\n".join(lines),
      parse_mode="HTML",
      disable_web_page_preview=True,
  )


def _stable_pick(seed_text, options):
  if not options:
    return ""
  digest = hashlib.md5(str(seed_text).encode("utf-8")).hexdigest()
  idx = int(digest[:8], 16) % len(options)
  return options[idx]


def _is_single_rune(item):
  cat = str(item.get("category") or "").strip().lower()
  name = str(item.get("name") or "").strip().lower()
  return cat == "runes_single" or ("руна" in name and "набор" not in name)


def _is_rune_set(item):
  cat = str(item.get("category") or "").strip().lower()
  name = str(item.get("name") or "").strip().lower()
  return cat == "runes_set" or ("руны" in name and "набор" in name)


def _collect_unique_photos(items):
  photos = []
  seen = set()
  for it in items:
    if isinstance(it, dict):
      p = it.get("photo")
      if p and p not in seen:
        seen.add(p)
        photos.append(p)
  return photos


def _build_item_hook(item):
  seed = f"{item.get('name')}|{item.get('meaning')}|{item.get('material')}"
  meaning = (
      None
      if is_empty_criterion(item.get("meaning"))
      else str(item.get("meaning")).strip()
  )

  if _is_single_rune(item):
    if meaning:
      options = [
          (
              f"Когда нужен точный акцент под задачу — «{escape_html(meaning)}»"
              " задаёт нужный вектор."
          ),
          (
              "Ручная отливка с характером: смысл здесь завязан на"
              f" «{escape_html(meaning)}»."
          ),
          (
              "Штучная вещь с плотным смыслом — тема руны здесь про"
              f" {escape_html(meaning.lower())}."
          ),
          (
              "Хороший вариант, если хочется иметь под рукой символ с фокусом на"
              f" «{escape_html(meaning)}»."
          ),
      ]
    else:
      options = [
          "Ручная отливка с чёткой формой и живой фактурой.",
          "Штучная работа из мастерской — без конвейерной штамповки.",
          "Аккуратная ручная работа, которую приятно держать в руках.",
      ]
    return _stable_pick(seed, options)

  if _is_rune_set(item):
    options = [
        "Цельный комплект для тех, кто берёт систему целиком, а не по кусочкам.",
        "Готовый рунный набор ручной работы — и для практики, и для сильного подарка.",
        "Собранный комплект в едином стиле — удобно, когда хочется всё и сразу.",
    ]
    return _stable_pick(seed, options)

  options = [
      "Сделано руками в мастерской — живая фактура и надёжное исполнение.",
      "Практичная вещь на каждый день без лишней мишуры.",
      "Удачный вариант, если хочется добавить в образ характер и деталь.",
  ]
  return _stable_pick(seed, options)


def _build_item_customization_note(item):
  seed = f"custom|{item.get('name')}|{item.get('category')}"
  if _is_single_rune(item):
    options = [
        (
            "💡 По запросу из руны можно сделать брелок: просверлим аккуратное"
            " отверстие под шнур или поставим штифт."
        ),
        (
            "💡 Хочешь носить как подвес или на ключах? Можем просверлить"
            " отверстие под шнур либо поставить штифт."
        ),
        (
            "💡 Если нужно сделать брелок — без проблем просверлим отверстие"
            " для шнура или установим штифт."
        ),
    ]
    return _stable_pick(seed, options)

  if _is_rune_set(item):
    return (
        "💡 Если потребуется доработка под твои задачи — напиши при заказе,"
        " обсудим детали."
    )

  return ""


def _build_item_cta(item):
  seed = f"cta|{item.get('name')}|{item.get('price')}"
  options = [
      "Приглянулась позиция — забирай в каталоге бота.",
      "Посмотреть подробнее и оформить заказ можно в каталоге бота.",
      "Если откликается — жми на кнопку ниже и оформляй в каталоге бота.",
      "Заглядывай в каталоге бота, чтобы забронировать без лишней переписки.",
  ]
  return _stable_pick(seed, options)


def build_channel_post_text(item):
  name = escape_html(item.get("name", "Товар"))
  hook = _build_item_hook(item)
  custom_note = _build_item_customization_note(item)
  cta = _build_item_cta(item)
  variants = _parse_variants_raw(item.get("color_variants"))

  lines = [f"🕸 <b>{name}</b>", f"<i>{hook}</i>", ""]
  if not is_empty_criterion(item.get("material")):
    lines.append(f"🧵 Материал: {escape_html(item.get('material'))}")
  if variants:
    lines.append(
        "🎨 Варианты исполнения:"
        f" <b>{escape_html(', '.join(variants))}</b>"
    )
  if not is_empty_criterion(item.get("meaning")):
    lines.append(f"🔮 Значение: {escape_html(item.get('meaning'))}")
  if item.get("price") is not None:
    lines.append(f"💵 Цена: <b>{escape_html(item.get('price'))} ₽</b>")
  if not is_empty_criterion(item.get("time")):
    lines.append(f"⏱ Срок изготовления: {escape_html(item.get('time'))}")

  if custom_note:
    lines.append(f"\n{custom_note}")
  lines.append(f"\n{cta}")
  return "\n".join(lines)


def build_category_restock_text(cat_key, cat_items):
  cat_title = CATEGORIES.get(cat_key, cat_key)
  seed = f"restock|{cat_key}|{len(cat_items)}"

  headers = [
      "🔥 <b>ПОПОЛНЕНИЕ В ХРАМЕ ПАУКА!</b>",
      "🕸 <b>СВЕЖЕЕ ПОПОЛНЕНИЕ В МАСТЕРСКОЙ</b>",
      "⚡ <b>ОБНОВИЛИ НАЛИЧИЕ В ХРАМЕ ПАУКА</b>",
  ]
  intros = [
      f"Подвезли позиции в раздел <b>{escape_html(cat_title)}</b> — можно выбирать.",
      f"В категории <b>{escape_html(cat_title)}</b> снова есть из чего выбрать.",
      f"Дополнили раздел <b>{escape_html(cat_title)}</b> новыми позициями.",
  ]
  outros = [
      "Выбрать и оформить заказ удобнее всего в каталоге бота.",
      "Открывай каталог бота, смотри детали и забирай своё.",
      "Все позиции уже ждут в каталоге бота.",
  ]

  lines = [
      _stable_pick(seed + "|h", headers),
      _stable_pick(seed + "|i", intros),
      f"Позиций в разделе: <b>{len(cat_items)}</b>\n",
  ]
  for idx, (_, item) in enumerate(cat_items[:25], 1):
    name = escape_html(item.get("name", "Товар"))
    price = escape_html(item.get("price", 0))
    lines.append(f"{idx}. {name} — <b>{price} ₽</b>")
  if len(cat_items) > 25:
    lines.append(f"\n<i>...и ещё {len(cat_items) - 25} позиций в каталоге бота</i>")

  if cat_key == "runes_single":
    lines.append(
        "\n💡 <i>Под любую руну при необходимости делаем отверстие под шнур"
        " или ставим штифт под брелок.</i>"
    )

  lines.append(f"\n{_stable_pick(seed + '|o', outros)}")
  return "\n".join(lines)


def get_posted_product_ids():
  try:
    url = f"{SUPABASE_URL}/rest/v1/channel_posted_products?select=product_id"
    resp = requests.get(url, headers=HEADERS, timeout=8)
    if resp.status_code == 200:
      return {
          str(row.get("product_id"))
          for row in resp.json()
          if row.get("product_id")
      }
  except Exception as e:
    print(f"Ошибка загрузки истории постов канала: {e}")
  return set()


def mark_products_as_posted(product_ids):
  if not product_ids:
    return
  try:
    url = f"{SUPABASE_URL}/rest/v1/channel_posted_products"
    payload = [{"product_id": str(pid)} for pid in product_ids]
    requests.post(url, headers=HEADERS, json=payload, timeout=8)
  except Exception as e:
    print(f"Ошибка записи истории постов канала: {e}")


def get_unposted_products_list():
  products = load_products()
  posted_ids = get_posted_product_ids()
  unposted = []
  for p_id, item in products.items():
    if str(p_id) not in posted_ids and isinstance(item, dict):
      copied = dict(item)
      copied["id"] = p_id
      unposted.append(copied)
  return unposted


def choose_auto_batch(unposted):
  total_left = len(unposted)
  if total_left <= 0:
    return [], 0

  if total_left >= 10:
    batch_size = random.choice([2, 3])
  elif total_left >= 4:
    batch_size = random.choice([1, 2])
  else:
    batch_size = 1

  batch_size = min(batch_size, total_left)
  batch = random.sample(unposted, k=batch_size)
  remaining_after = total_left - len(batch)

  if remaining_after <= 0:
    approx_days = 0
  elif remaining_after >= 10:
    approx_days = max(1, round(remaining_after / 2.2))
  else:
    approx_days = max(1, round(remaining_after / 1.5))

  return batch, approx_days


def build_auto_digest_text(batch):
  if len(batch) == 1:
    return build_channel_post_text(batch[0])

  seed = "|".join(str(it.get("name") or "") for it in batch)
  intros = [
      "Собрал подборку из мастерской — разные акценты на выбор:",
      "Несколько позиций из актуального наличия в Храме Паука:",
      "Живая подборка из мастерской — смотри, что ближе под задачу:",
  ]
  outros = [
      (
          "Каждая позиция есть в каталоге бота — заглядывай, смотри детали и"
          " оформляй заказ."
      ),
      "Выбрать и забрать можно через каталог бота — без лишней суеты.",
      "Смотри подробности и оформляй заказ в каталоге бота.",
  ]

  lines = [
      "🕸 <b>ПОДБОРКА ИЗ ХРАМА ПАУКА</b>",
      f"<i>{escape_html(_stable_pick(seed + '|i', intros))}</i>\n",
  ]

  has_single_rune = False
  for idx, item in enumerate(batch, 1):
    name = escape_html(item.get("name", "Товар"))
    price = escape_html(item.get("price", 0))
    meaning = (
        None
        if is_empty_criterion(item.get("meaning"))
        else str(item.get("meaning")).strip()
    )
    material = (
        None
        if is_empty_criterion(item.get("material"))
        else str(item.get("material")).strip()
    )
    time_val = (
        None
        if is_empty_criterion(item.get("time"))
        else str(item.get("time")).strip()
    )

    if _is_single_rune(item):
      has_single_rune = True

    entry = f"{idx}. <b>{name}</b> — <b>{price} ₽</b>"
    if meaning:
      entry += f"\n   🔮 <i>{escape_html(meaning)}</i>"
    if material:
      entry += f"\n   🧵 {escape_html(material)}"
    if time_val:
      entry += f"\n   ⏱ Срок: {escape_html(time_val)}"
    lines.append(entry)

  if has_single_rune:
    lines.append(
        "\n💡 <i>Под отдельные руны по запросу делаем отверстие под шнур или"
        " ставим штифт под брелок.</i>"
    )

  lines.append(f"\n{escape_html(_stable_pick(seed + '|o', outros))}")
  return "\n".join(lines)


def run_daily_channel_autopost(slot_label=None, min_interval_sec=120):
  global _last_autopost_ts

  if not _autopost_lock.acquire(blocking=False):
    return

  try:
    now_ts = time.monotonic()
    if min_interval_sec and (now_ts - _last_autopost_ts) < min_interval_sec:
      return

    label = slot_label or datetime.now(LOCAL_TZ).strftime("%H:%M")
    unposted = get_unposted_products_list()
    if not unposted:
      try:
        bot.send_message(
            ADMIN_ID,
            f"⚠️ <b>Автопост ({escape_html(label)}) не отправлен:</b> новые"
            " товары для публикации закончились. Добавь позиции в каталог.",
            parse_mode="HTML",
        )
      except Exception as e:
        print(f"Ошибка уведомления админа об окончании запаса: {e}")
      return

    batch, approx_days = choose_auto_batch(unposted)
    text = build_auto_digest_text(batch)
    photos = _collect_unique_photos(batch)

    send_payload_to_channel({"text": text, "photos": photos})
    mark_products_as_posted(
        [it.get("id") for it in batch if it.get("id") is not None]
    )
    _last_autopost_ts = time.monotonic()

    left_after = len(unposted) - len(batch)
    names_str = ", ".join(escape_html(it.get("name", "Товар")) for it in batch)
    try:
      bot.send_message(
          ADMIN_ID,
          f"✅ <b>Автопост ({escape_html(label)}) отправлен</b> ({len(batch)}"
          f" шт.): {names_str}\n"
          f"📦 Осталось свежих товаров: <b>{left_after}</b> "
          f"(хватит примерно на <b>{approx_days}</b> постов/дн.).",
          parse_mode="HTML",
      )
    except Exception as e:
      print(f"Ошибка уведомления админа об автопосте: {e}")
  finally:
    _autopost_lock.release()


def autopost_scheduler_loop():
  fired_keys = set()
  while True:
    try:
      now_local = datetime.now(LOCAL_TZ)
      today_str = now_local.strftime("%Y-%m-%d")
      hhmm_now = now_local.strftime("%H:%M")

      fired_keys = {k for k in fired_keys if k.startswith(today_str)}

      schedules = load_autopost_schedules()
      for row in schedules:
        if not row.get("enabled"):
          continue
        t_str = row.get("time_str")
        run_key = f"{today_str}_{t_str}"
        if t_str == hhmm_now and run_key not in fired_keys:
          fired_keys.add(run_key)
          run_daily_channel_autopost(slot_label=t_str)
    except Exception as e:
      print(f"Ошибка в цикле автопоста: {e}")
    time.sleep(20)


def build_schedules_menu(chat_id, notice=None):
  schedules = load_autopost_schedules()
  enabled_times = [s["time_str"] for s in schedules if s.get("enabled")]

  lines = [
      "⏰ <b>Будильники автопостинга</b> (<code>Asia/Yekaterinburg</code>)\n"
  ]
  if notice:
    lines.append(f"<i>{escape_html(notice)}</i>\n")

  if not schedules:
    lines.append("Список расписаний пока пуст. Добавь время ниже.")
  else:
    for s in schedules:
      icon = "✅" if s.get("enabled") else "⏸"
      status_txt = "вкл" if s.get("enabled") else "выкл"
      lines.append(f"{icon} <b>{s['time_str']}</b> — {status_txt}")

  active_summary = ", ".join(enabled_times) if enabled_times else "нет активных"
  lines.append(f"\nАктивные запуски: <b>{escape_html(active_summary)}</b>")

  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  for s in schedules:
    icon = "✅" if s.get("enabled") else "⏸"
    sched_id = s["id"]
    markup.add(
        telebot.types.InlineKeyboardButton(
            f"{icon} {s['time_str']} (вкл/выкл)",
            callback_data=f"sched_toggle_{sched_id}",
        ),
        telebot.types.InlineKeyboardButton(
            f"🗑 {s['time_str']}", callback_data=f"sched_del_{sched_id}"
        ),
    )

  markup.add(
      telebot.types.InlineKeyboardButton(
          "➕ Ввести своё время (ЧЧ:ММ)", callback_data="sched_add_custom"
      )
  )

  quick_btns = [
      telebot.types.InlineKeyboardButton(
          f"+ {qt}", callback_data=f"sched_quick_{qt}"
      )
      for qt in QUICK_ALARM_TIMES
  ]
  markup.row(*quick_btns[:3])
  markup.row(*quick_btns[3:])

  markup.add(
      telebot.types.InlineKeyboardButton(
          "🚀 Запустить автопост сейчас", callback_data="sched_run_now"
      ),
      telebot.types.InlineKeyboardButton(
          "🛍 В каталог", callback_data="catalog"
      ),
  )
  return "\n".join(lines), markup


@bot.message_handler(
    func=lambda msg: msg.text == "⏰ Автопосты" and msg.from_user.id == ADMIN_ID
)
def handle_admin_schedules_menu(message):
  chat_id = message.chat.id
  clear_user_states(chat_id)
  text, markup = build_schedules_menu(chat_id)
  bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)


@bot.callback_query_handler(
    func=lambda call: call.data == "sched_add_custom"
    and call.from_user.id == ADMIN_ID
)
def on_sched_add_custom(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  schedule_states[chat_id] = {"step": "wait_time"}
  markup = telebot.types.InlineKeyboardMarkup()
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🔙 Назад к списку", callback_data="sched_back"
      )
  )
  send_or_edit_admin_prompt(
      chat_id,
      call.message.message_id,
      "✍️ Введи время автопоста в формате <code>ЧЧ:ММ</code> (например,"
      " <code>18:30</code>):",
      markup,
  )


@bot.callback_query_handler(
    func=lambda call: call.data == "sched_back"
    and call.from_user.id == ADMIN_ID
)
def on_sched_back(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  schedule_states.pop(chat_id, None)
  text, markup = build_schedules_menu(chat_id)
  send_or_edit_admin_prompt(chat_id, call.message.message_id, text, markup)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("sched_quick_")
    and call.from_user.id == ADMIN_ID
)
def on_sched_quick_add(call):
  chat_id = call.message.chat.id
  t_str = call.data.replace("sched_quick_", "", 1)
  ok, msg_txt = add_autopost_schedule(t_str)
  bot.answer_callback_query(call.id, msg_txt)
  text, markup = build_schedules_menu(chat_id, notice=msg_txt)
  send_or_edit_admin_prompt(chat_id, call.message.message_id, text, markup)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("sched_toggle_")
    and call.from_user.id == ADMIN_ID
)
def on_sched_toggle(call):
  chat_id = call.message.chat.id
  sched_id = call.data.replace("sched_toggle_", "", 1)
  ok = toggle_autopost_schedule(sched_id)
  bot.answer_callback_query(
      call.id, "Обновил состояние" if ok else "Не найдено"
  )
  text, markup = build_schedules_menu(chat_id)
  send_or_edit_admin_prompt(chat_id, call.message.message_id, text, markup)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("sched_del_")
    and call.from_user.id == ADMIN_ID
)
def on_sched_delete(call):
  chat_id = call.message.chat.id
  sched_id = call.data.replace("sched_del_", "", 1)
  ok = delete_autopost_schedule(sched_id)
  bot.answer_callback_query(call.id, "Удалено" if ok else "Не найдено")
  text, markup = build_schedules_menu(
      chat_id, notice="Слот удалён" if ok else None
  )
  send_or_edit_admin_prompt(chat_id, call.message.message_id, text, markup)


@bot.callback_query_handler(
    func=lambda call: call.data == "sched_run_now"
    and call.from_user.id == ADMIN_ID
)
def on_sched_run_now(call):
  bot.answer_callback_query(call.id, "Запускаю...")
  chat_id = call.message.chat.id
  run_daily_channel_autopost(slot_label="ручной запуск", min_interval_sec=5)
  text, markup = build_schedules_menu(
      chat_id, notice="Выполнен ручной запуск автопоста."
  )
  send_or_edit_admin_prompt(chat_id, call.message.message_id, text, markup)


@bot.message_handler(
    func=lambda msg: msg.chat.id in schedule_states
    and msg.from_user.id == ADMIN_ID
)
def process_schedule_time_input(message):
  chat_id = message.chat.id
  raw = (message.text or "").strip()
  if not raw:
    return
  if raw.startswith("/"):
    schedule_states.pop(chat_id, None)
    return

  ok, msg_txt = add_autopost_schedule(raw)
  if ok:
    schedule_states.pop(chat_id, None)
    text, markup = build_schedules_menu(chat_id, notice=msg_txt)
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)
  else:
    bot.send_message(
        chat_id,
        f"❌ {escape_html(msg_txt)}\nВведи время в формате <code>ЧЧ:ММ</code>:",
        parse_mode="HTML",
    )


def send_payload_to_channel(draft):
  bot_username = bot.get_me().username
  channel_markup = telebot.types.InlineKeyboardMarkup()
  if bot_username:
    channel_markup.add(
        telebot.types.InlineKeyboardButton(
            "🛒 Открыть каталог в боте", url=f"https://t.me/{bot_username}"
        )
    )
  text = draft["text"]
  photos = draft.get("photos")
  if photos is None and draft.get("photo"):
    photos = [draft.get("photo")]
  photos = photos or []

  if len(photos) > 1:
    media = []
    caption_attached = False
    for idx, p in enumerate(photos[:10]):
      if idx == 0 and len(text) <= 1024:
        media.append(
            telebot.types.InputMediaPhoto(p, caption=text, parse_mode="HTML")
        )
        caption_attached = True
      else:
        media.append(telebot.types.InputMediaPhoto(p))

    bot.send_media_group(CHANNEL_USERNAME, media)
    if not caption_attached:
      bot.send_message(
          CHANNEL_USERNAME,
          text,
          parse_mode="HTML",
          reply_markup=channel_markup if bot_username else None,
      )
    elif bot_username:
      bot.send_message(
          CHANNEL_USERNAME,
          "👇 Выбрать и оформить заказ можно в каталоге бота:",
          reply_markup=channel_markup,
      )
  elif len(photos) == 1:
    photo = photos[0]
    if len(text) <= 1024:
      bot.send_photo(
          CHANNEL_USERNAME,
          photo,
          caption=text,
          parse_mode="HTML",
          reply_markup=channel_markup,
      )
    else:
      bot.send_photo(CHANNEL_USERNAME, photo)
      bot.send_message(
          CHANNEL_USERNAME,
          text,
          parse_mode="HTML",
          reply_markup=channel_markup,
      )
  else:
    bot.send_message(
        CHANNEL_USERNAME,
        text,
        parse_mode="HTML",
        reply_markup=channel_markup,
    )


@bot.message_handler(
    func=lambda msg: msg.text == "📢 В канал" and msg.from_user.id == ADMIN_ID
)
def handle_admin_channel_menu(message):
  chat_id = message.chat.id
  clear_user_states(chat_id)
  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "📦 Выбрать товар", callback_data="chpub_mode_item"
      ),
      telebot.types.InlineKeyboardButton(
          "📂 Пополнение категории", callback_data="chpub_mode_cat"
      ),
      telebot.types.InlineKeyboardButton(
          "❌ Отмена", callback_data="chpub_cancel"
      ),
  )
  bot.send_message(
      chat_id,
      "📢 <b>Публикация в канал</b> <code>@TheSpiderTemple</code>\n\n"
      "Что отправим?",
      parse_mode="HTML",
      reply_markup=markup,
  )


@bot.callback_query_handler(
    func=lambda call: call.data == "chpub_cancel"
    and call.from_user.id == ADMIN_ID
)
def on_chpub_cancel(call):
  bot.answer_callback_query(call.id, "Отменено")
  clear_user_states(call.message.chat.id)
  send_or_edit_admin_prompt(
      call.message.chat.id, call.message.message_id, "Публикация отменена."
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("chpub_mode_")
    and call.from_user.id == ADMIN_ID
)
def on_chpub_mode(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  mode = call.data.replace("chpub_mode_", "", 1)

  if mode == "cat":
    markup = telebot.types.InlineKeyboardMarkup(row_width=1)
    for cat_key, cat_name in CATEGORIES.items():
      markup.add(
          telebot.types.InlineKeyboardButton(
              f"📂 {cat_name}", callback_data=f"chpub_cat_{cat_key}"
          )
      )
    markup.add(
        telebot.types.InlineKeyboardButton(
            "❌ Отмена", callback_data="chpub_cancel"
        )
    )
    send_or_edit_admin_prompt(
        chat_id,
        call.message.message_id,
        "Выбери категорию для поста о пополнении:",
        markup,
    )
    return

  products = load_products()
  if not products:
    send_or_edit_admin_prompt(
        chat_id, call.message.message_id, "В базе пока нет товаров."
    )
    return

  ordered_ids = list(products.keys())[:30]
  channel_publish_states[chat_id] = {"item_ids": ordered_ids}

  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  for idx, p_id in enumerate(ordered_ids):
    item = products[p_id]
    title = str(item.get("name") or f"#{p_id}")
    price = item.get("price")
    label = f"{title} — {price} ₽" if price is not None else title
    markup.add(
        telebot.types.InlineKeyboardButton(
            label[:64], callback_data=f"chpub_pick_{idx}"
        )
    )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "❌ Отмена", callback_data="chpub_cancel"
      )
  )
  send_or_edit_admin_prompt(
      chat_id,
      call.message.message_id,
      "Выбери товар для отправки в канал:",
      markup,
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("chpub_pick_")
    and call.from_user.id == ADMIN_ID
)
def on_chpub_pick_item(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  idx_str = call.data.replace("chpub_pick_", "", 1)
  state = channel_publish_states.get(chat_id, {})
  item_ids = state.get("item_ids") or []

  if not idx_str.isdigit() or int(idx_str) >= len(item_ids):
    bot.send_message(chat_id, "Список устарел, нажми «📢 В канал» заново.")
    return

  item_id = item_ids[int(idx_str)]
  products = load_products()
  item = products.get(item_id)
  if not item:
    bot.send_message(chat_id, "Товар не найден в базе.")
    return

  channel_publish_states[chat_id] = {
      "text": build_channel_post_text(item),
      "photos": _collect_unique_photos([item]),
  }
  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "✅ Отправить в канал", callback_data="chpub_confirm"
      ),
      telebot.types.InlineKeyboardButton(
          "❌ Отмена", callback_data="chpub_cancel"
      ),
  )
  preview = (
      "<b>Предпросмотр поста:</b>\n\n"
      f"{channel_publish_states[chat_id]['text']}"
  )
  bot.send_message(chat_id, preview, parse_mode="HTML", reply_markup=markup)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("chpub_cat_")
    and call.from_user.id == ADMIN_ID
)
def on_chpub_pick_cat(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  cat_key = call.data.replace("chpub_cat_", "", 1)

  products = load_products()
  cat_items = get_category_items(products, cat_key)
  if not cat_items:
    bot.send_message(chat_id, "В этой категории пока нет товаров.")
    return

  cat_photos = _collect_unique_photos([it for _, it in cat_items])
  channel_publish_states[chat_id] = {
      "text": build_category_restock_text(cat_key, cat_items),
      "photos": cat_photos,
  }
  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "✅ Отправить в канал", callback_data="chpub_confirm"
      ),
      telebot.types.InlineKeyboardButton(
          "❌ Отмена", callback_data="chpub_cancel"
      ),
  )
  preview = (
      "<b>Предпросмотр уведомления о пополнении:</b>\n\n"
      f"{channel_publish_states[chat_id]['text']}"
  )
  bot.send_message(chat_id, preview, parse_mode="HTML", reply_markup=markup)


@bot.callback_query_handler(
    func=lambda call: call.data == "chpub_confirm"
    and call.from_user.id == ADMIN_ID
)
def on_chpub_confirm(call):
  chat_id = call.message.chat.id
  draft = channel_publish_states.pop(chat_id, None)
  if not draft or "text" not in draft:
    bot.answer_callback_query(call.id, "Черновик не найден", show_alert=True)
    return

  try:
    send_payload_to_channel(draft)
    bot.answer_callback_query(call.id, "Отправлено!")
    send_or_edit_admin_prompt(
        chat_id,
        call.message.message_id,
        f"✅ Опубликовано в канале <code>{escape_html(CHANNEL_USERNAME)}</code>!",
    )
  except Exception as e:
    bot.answer_callback_query(call.id, "Ошибка отправки", show_alert=True)
    send_or_edit_admin_prompt(
        chat_id,
        call.message.message_id,
        f"❌ Ошибка отправки в канал: <code>{escape_html(e)}</code>",
    )


def show_main_menu(chat_id, message_id=None, user_id=None):
  effective_user_id = user_id if user_id is not None else chat_id
  markup = telebot.types.InlineKeyboardMarkup()
  markup.add(
      telebot.types.InlineKeyboardButton("🛍 Каталог", callback_data="catalog")
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🪡 Кастомный браслет", callback_data="custom_bracelet"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🔪 Кастомный брелок / темляк", callback_data="custom_lanyard"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🛒 Корзина", callback_data="view_cart"
      )
  )

  text = (
      "Приветствую! Добро пожаловать в мастерскую Храм Паука.\n\nГлавное меню:"
  )
  reply_kb = get_reply_markup(effective_user_id)
  if message_id:
    try:
      bot.edit_message_text(text, chat_id, message_id, reply_markup=markup)
      return
    except Exception:
      pass
  bot.send_message(chat_id, text, reply_markup=reply_kb)
  bot.send_message(chat_id, "Выбери действие:", reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data == "main_menu")
def back_to_menu(call):
  bot.answer_callback_query(call.id)
  clear_user_states(call.message.chat.id)
  show_main_menu(
      call.message.chat.id, call.message.message_id, user_id=call.from_user.id
  )


def _prompt_add_material(chat_id):
  admin_states[chat_id]["step"] = "material"
  bot.send_message(
      chat_id,
      "🧵 Введи <b>материал</b> (например: <code>Эпоксидная смола</code>)"
      " или нажми «⏭ Пропустить»:",
      parse_mode="HTML",
      reply_markup=_skip_markup("add_skip_material"),
  )


def _prompt_add_color(chat_id):
  admin_states[chat_id]["step"] = "color"
  bot.send_message(
      chat_id,
      "🎨 Введи <b>цвет</b> (например: <code>Тёмно-серый мрамор</code>)"
      " или нажми «⏭ Пропустить»:",
      parse_mode="HTML",
      reply_markup=_skip_markup("add_skip_color"),
  )


def _prompt_after_color(chat_id):
  st = admin_states.get(chat_id)
  if not st:
    return
  if st.get("category") == "runes_single":
    st["step"] = "meaning"
    bot.send_message(
        chat_id,
        "🔮 Введи <b>значение</b> руны (например: <code>Защита, сила</code>)"
        " или нажми «⏭ Пропустить»:",
        parse_mode="HTML",
        reply_markup=_skip_markup("add_skip_meaning"),
    )
  else:
    st["step"] = "price"
    bot.send_message(
        chat_id,
        "💵 Введи <b>цену</b> товара (только цифры, например: <code>2800</code>)"
        " или нажми «⏭ Пропустить»:",
        parse_mode="HTML",
        reply_markup=_skip_markup("add_skip_price"),
    )


def _prompt_add_price(chat_id):
  admin_states[chat_id]["step"] = "price"
  bot.send_message(
      chat_id,
      "💵 Введи <b>цену</b> товара (только цифры, например: <code>2800</code>)"
      " или нажми «⏭ Пропустить»:",
      parse_mode="HTML",
      reply_markup=_skip_markup("add_skip_price"),
  )


def _prompt_add_time(chat_id):
  admin_states[chat_id]["step"] = "time"
  bot.send_message(
      chat_id,
      "⏱ Введи <b>срок изготовления</b> (например: <code>2-3 дня</code>)"
      " или нажми «⏭ Пропустить»:",
      parse_mode="HTML",
      reply_markup=_skip_markup("add_skip_time"),
  )


def _finalize_new_product(chat_id):
  state = admin_states.get(chat_id)
  if not state:
    return

  cat_key = state["category"]
  if cat_key == "custom_materials":
    cm_kind = state.get("cm_kind") or "bead"
    entry = {
        "id": f"{cm_kind}_{uuid.uuid4().hex[:8]}",
        "name": state["name"],
        "photo": state.get("photo"),
        "extra_price": int(state.get("price") or 0),
        "material": state.get("material"),
        "color": state.get("color"),
        "color_variants": [],
        "for_bracelet": True,
        "for_lanyard": True,
    }
    save_custom_catalog_entry(cm_kind, entry)
    clear_user_states(chat_id)

    markup = telebot.types.InlineKeyboardMarkup(row_width=1)
    if cm_kind == "bead":
      markup.add(
          telebot.types.InlineKeyboardButton(
              "➕ Добавить в категорию «Бусины, фигурки»",
              callback_data="add_cm_bead_to_shop",
          )
      )
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🧩 Открыть «Материалы и бусины»", callback_data="cm_back"
        ),
        telebot.types.InlineKeyboardButton(
            "➕ Добавить ещё", callback_data="admin_reopen_add"
        ),
        telebot.types.InlineKeyboardButton("🛍 В каталог", callback_data="catalog"),
    )
    bot.send_message(
        chat_id,
        "✅ Сохранено в <b>«Материалы и бусины»</b> (только кастом, в"
        " основных категориях не отображается):"
        f" <b>{escape_html(state['name'])}</b>",
        parse_mode="HTML",
        reply_markup=markup,
    )
    return

  full_material_str = build_material_string(
      state.get("material"), state.get("color")
  )
  meaning_val = (
      None
      if is_empty_criterion(state.get("meaning"))
      else str(state.get("meaning")).strip()
  )
  time_val = (
      None
      if is_empty_criterion(state.get("time"))
      else str(state.get("time")).strip()
  )
  price_val = state.get("price")

  generated_id = str(uuid.uuid4())
  try:
    url = f"{SUPABASE_URL}/rest/v1/products"
    payload = {
        "id": generated_id,
        "category": cat_key,
        "name": state["name"],
        "price": price_val,
        "material": full_material_str,
        "meaning": meaning_val,
        "time": time_val,
        "photo": state.get("photo"),
    }
    res = requests.post(url, headers=HEADERS, json=payload, timeout=8)
    if res.status_code in [200, 201]:
      if cat_key == "beads":
        cat_data = load_custom_catalog(sync_remote=False)
        cat_data["beads"].append(
            _normalize_cm_entry(
                "bead",
                {
                    "id": f"bead_{uuid.uuid4().hex[:8]}",
                    "name": state["name"],
                    "photo": state.get("photo"),
                    "extra_price": 0,
                    "material": state.get("material"),
                    "color": state.get("color"),
                    "color_variants": [],
                    "for_bracelet": True,
                    "for_lanyard": True,
                },
            )
        )
        _save_local_custom_catalog(cat_data)

      markup = telebot.types.InlineKeyboardMarkup()
      markup.add(
          telebot.types.InlineKeyboardButton(
              "🚀 Да, запустить дроп",
              callback_data=f"broadcast_yes_{generated_id}",
          ),
          telebot.types.InlineKeyboardButton(
              "🙅‍♂️ Нет, просто сохранить", callback_data="broadcast_no"
          ),
      )
      bot.send_message(
          chat_id,
          (
              "✅ Товар успешно добавлен в базу!\n\n<b>Опубликовать новинку"
              " в канал и разослать клиентам?</b>"
          ),
          parse_mode="HTML",
          reply_markup=markup,
      )
    else:
      bot.send_message(chat_id, f"❌ Ошибка сохранения в БД: {res.text}")
  except Exception as e:
    bot.send_message(chat_id, f"❌ Ошибка: {e}")

  clear_user_states(chat_id)


@bot.callback_query_handler(
    func=lambda call: call.data == "add_cm_bead_to_shop"
    and call.from_user.id == ADMIN_ID
)
def on_add_cm_bead_to_shop(call):
  bot.answer_callback_query(call.id)
  cat = load_custom_catalog(sync_remote=False)
  beads = cat["beads"]
  if not beads:
    return
  idx = len(beads) - 1
  chat_id = call.message.chat.id
  admin_states[chat_id] = {
      "step": "cm_existing_bead_shop_price",
      "cm_idx": idx,
      "msg_id": call.message.message_id,
  }
  send_or_edit_admin_prompt(
      chat_id,
      call.message.message_id,
      f"🛍 Добавление бусины <b>{escape_html(beads[idx].get('name'))}</b> в"
      " категорию <b>«Бусины, фигурки»</b>.\n\n"
      "Введи <b>цену для витрины</b> (число, например <code>450</code>) или"
      " нажми «⏭ Пропустить»:",
      _skip_markup(f"cm_skip_existing_shop_{idx}"),
  )


@bot.callback_query_handler(
    func=lambda call: call.data == "admin_reopen_add"
    and call.from_user.id == ADMIN_ID
)
def on_admin_reopen_add(call):
  bot.answer_callback_query(call.id)
  _send_add_category_menu(call.message.chat.id, call.message.message_id)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("add_skip_")
    and call.from_user.id == ADMIN_ID
)
def handle_add_skip_criterion(call):
  bot.answer_callback_query(call.id, "Пропущено")
  chat_id = call.message.chat.id
  st = admin_states.get(chat_id)
  if not st:
    return
  crit = call.data.replace("add_skip_", "", 1)

  if crit == "photo" and st.get("step") == "photo":
    st["photo"] = None
    _prompt_add_material(chat_id)
  elif crit == "material" and st.get("step") == "material":
    st["material"] = None
    _prompt_add_color(chat_id)
  elif crit == "color" and st.get("step") == "color":
    st["color"] = None
    _prompt_after_color(chat_id)
  elif crit == "meaning" and st.get("step") == "meaning":
    st["meaning"] = None
    _prompt_add_price(chat_id)
  elif crit == "price" and st.get("step") == "price":
    st["price"] = None
    if st.get("category") == "custom_materials":
      _finalize_new_product(chat_id)
    else:
      _prompt_add_time(chat_id)
  elif crit == "time" and st.get("step") == "time":
    st["time"] = None
    _finalize_new_product(chat_id)


def _send_add_category_menu(chat_id, message_id=None):
  admin_states[chat_id] = {"step": "category"}
  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  for cat_key, cat_name in ADD_PRODUCT_CATEGORIES.items():
    markup.add(
        telebot.types.InlineKeyboardButton(
            cat_name, callback_data=f"admin_cat_{cat_key}"
        )
    )
  markup.add(
      telebot.types.InlineKeyboardButton("🛍 В каталог", callback_data="catalog")
  )
  text = "🛠 <b>Добавление нового товара</b>\n\nВыбери категорию:"
  if message_id:
    send_or_edit_admin_prompt(chat_id, message_id, text, markup)
  else:
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)


@bot.message_handler(
    func=lambda msg: msg.text == "➕ Добавить товар"
    and msg.from_user.id == ADMIN_ID
)
def start_add_product_msg(message):
  _send_add_category_menu(message.chat.id)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("admin_cat_")
    and call.from_user.id == ADMIN_ID
)
def admin_choose_category(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  cat_key = call.data.replace("admin_cat_", "")

  if chat_id not in admin_states:
    admin_states[chat_id] = {}
  admin_states[chat_id]["category"] = cat_key

  if cat_key == "custom_materials":
    admin_states[chat_id]["step"] = "cm_subkind"
    markup = telebot.types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🔮 Бусина (только кастом)", callback_data="add_cmkind_bead"
        ),
        telebot.types.InlineKeyboardButton(
            "🎨 Цвет паракорда (только кастом)", callback_data="add_cmkind_color"
        ),
        telebot.types.InlineKeyboardButton(
            "🕸 Плетение (только кастом)", callback_data="add_cmkind_weave"
        ),
    )
    send_or_edit_admin_prompt(
        chat_id,
        call.message.message_id,
        "🧩 <b>Материалы и бусины (только кастом)</b>\n\n"
        "Позиция не попадёт в основные витринные категории. Что добавляем?",
        markup,
    )
    return

  admin_states[chat_id]["step"] = "name"
  bot.edit_message_text(
      "✍️ Введи **название** товара:",
      chat_id,
      call.message.message_id,
      parse_mode="Markdown",
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("add_cmkind_")
    and call.from_user.id == ADMIN_ID
)
def on_add_cmkind_choose(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  cm_kind = call.data.replace("add_cmkind_", "", 1)
  if cm_kind not in ("bead", "color", "weave"):
    return
  admin_states[chat_id] = {
      "category": "custom_materials",
      "cm_kind": cm_kind,
      "step": "name",
  }
  send_or_edit_admin_prompt(
      chat_id,
      call.message.message_id,
      "✍️ Введи <b>название</b> позиции для кастома:",
  )


@bot.message_handler(
    func=lambda msg: msg.chat.id in admin_states
    and admin_states[msg.chat.id].get("step") == "name"
    and msg.from_user.id == ADMIN_ID
)
def admin_step_name(message):
  chat_id = message.chat.id
  if message.text.startswith("/"):
    clear_user_states(chat_id)
    return
  val = (message.text or "").strip()
  if not val:
    bot.send_message(chat_id, "❌ Введи название.")
    return
  admin_states[chat_id]["name"] = val
  admin_states[chat_id]["step"] = "photo"
  bot.send_message(
      chat_id,
      "📸 Пришли <b>фотографию</b> или нажми «⏭ Пропустить»:",
      parse_mode="HTML",
      reply_markup=_skip_markup("add_skip_photo"),
  )


@bot.message_handler(
    content_types=["photo", "text"],
    func=lambda msg: msg.chat.id in admin_states
    and admin_states[msg.chat.id].get("step") == "photo"
    and msg.from_user.id == ADMIN_ID,
)
def admin_step_photo(message):
  chat_id = message.chat.id

  if message.photo:
    photo_id = message.photo[-1].file_id
    admin_states[chat_id]["photo"] = photo_id
  elif message.text:
    if message.text.startswith("/"):
      clear_user_states(chat_id)
      return
    if is_empty_criterion(message.text):
      admin_states[chat_id]["photo"] = None
    else:
      bot.send_message(
          chat_id,
          "❌ Пришли фото картинкой или нажми «⏭ Пропустить».",
          reply_markup=_skip_markup("add_skip_photo"),
      )
      return
  else:
    return

  _prompt_add_material(chat_id)


@bot.message_handler(
    func=lambda msg: msg.chat.id in admin_states
    and admin_states[msg.chat.id].get("step") == "material"
    and msg.from_user.id == ADMIN_ID
)
def admin_step_material(message):
  chat_id = message.chat.id
  text = (message.text or "").strip()
  if text.startswith("/"):
    clear_user_states(chat_id)
    return
  admin_states[chat_id]["material"] = None if is_empty_criterion(text) else text
  _prompt_add_color(chat_id)


@bot.message_handler(
    func=lambda msg: msg.chat.id in admin_states
    and admin_states[msg.chat.id].get("step") == "color"
    and msg.from_user.id == ADMIN_ID
)
def admin_step_color(message):
  chat_id = message.chat.id
  text = (message.text or "").strip()
  if text.startswith("/"):
    clear_user_states(chat_id)
    return
  admin_states[chat_id]["color"] = None if is_empty_criterion(text) else text
  _prompt_after_color(chat_id)


@bot.message_handler(
    func=lambda msg: msg.chat.id in admin_states
    and admin_states[msg.chat.id].get("step") == "meaning"
    and msg.from_user.id == ADMIN_ID
)
def admin_step_meaning(message):
  chat_id = message.chat.id
  text = (message.text or "").strip()
  if text.startswith("/"):
    clear_user_states(chat_id)
    return
  admin_states[chat_id]["meaning"] = None if is_empty_criterion(text) else text
  _prompt_add_price(chat_id)


@bot.message_handler(
    func=lambda msg: msg.chat.id in admin_states
    and admin_states[msg.chat.id].get("step") == "price"
    and msg.from_user.id == ADMIN_ID
)
def admin_step_price(message):
  chat_id = message.chat.id
  text = (message.text or "").strip()
  if text.startswith("/"):
    clear_user_states(chat_id)
    return
  if is_empty_criterion(text):
    admin_states[chat_id]["price"] = None
    if admin_states[chat_id].get("category") == "custom_materials":
      _finalize_new_product(chat_id)
    else:
      _prompt_add_time(chat_id)
    return
  cleaned = text.replace("₽", "").replace(" ", "")
  try:
    admin_states[chat_id]["price"] = int(cleaned)
    if admin_states[chat_id].get("category") == "custom_materials":
      _finalize_new_product(chat_id)
    else:
      _prompt_add_time(chat_id)
  except ValueError:
    bot.send_message(
        chat_id,
        "❌ Цена должна быть числом. Введи число или нажми «⏭ Пропустить»:",
        reply_markup=_skip_markup("add_skip_price"),
    )


@bot.message_handler(
    func=lambda msg: msg.chat.id in admin_states
    and admin_states[msg.chat.id].get("step") == "time"
    and msg.from_user.id == ADMIN_ID
)
def admin_step_time(message):
  chat_id = message.chat.id
  text = (message.text or "").strip()
  if text.startswith("/"):
    clear_user_states(chat_id)
    return
  admin_states[chat_id]["time"] = None if is_empty_criterion(text) else text
  _finalize_new_product(chat_id)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("broadcast_")
    and call.from_user.id == ADMIN_ID
)
def handle_broadcast_decision(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id

  if call.data == "broadcast_no":
    bot.edit_message_text(
        "👍 Товар добавлен в каталог.", chat_id, call.message.message_id
    )
    return

  item_id = call.data.replace("broadcast_yes_", "")
  products = load_products()
  item = products.get(item_id)

  if not item:
    bot.edit_message_text(
        "❌ Товар не найден для рассылки.", chat_id, call.message.message_id
    )
    return

  post_text = build_channel_post_text(item)
  bot_username = bot.get_me().username
  channel_markup = telebot.types.InlineKeyboardMarkup()
  channel_markup.add(
      telebot.types.InlineKeyboardButton(
          "🛒 Открыть каталог в боте", url=f"https://t.me/{bot_username}"
      )
  )

  try:
    if item.get("photo"):
      bot.send_photo(
          CHANNEL_USERNAME,
          item.get("photo"),
          caption=post_text,
          parse_mode="HTML",
          reply_markup=channel_markup,
      )
    else:
      bot.send_message(
          CHANNEL_USERNAME,
          post_text,
          parse_mode="HTML",
          reply_markup=channel_markup,
      )
  except Exception as e:
    print(f"Ошибка публикации в канал: {e}")

  all_users = get_all_users()
  success_count = 0
  price_part = (
      f" ({item.get('price')} ₽)" if item.get("price") is not None else ""
  )

  for row in all_users:
    uid = row.get("chat_id") if isinstance(row, dict) else row
    if not uid or int(uid) == ADMIN_ID:
      continue
    try:
      client_msg = (
          f"🔥 **Пополнение в Храме Паука!**\n\nДоступна новинка:"
          f" *{item.get('name')}*{price_part}.\nЗацени в каталоге бота!"
      )
      bot.send_message(int(uid), client_msg, parse_mode="Markdown")
      success_count += 1
    except Exception:
      pass

  bot.edit_message_text(
      (
          f"✅ Дроп успешно улетел в канал и в лички ({success_count}"
          " клиентам)!"
      ),
      chat_id,
      call.message.message_id,
  )


def send_or_edit_admin_prompt(chat_id, message_id, text, reply_markup=None):
  kb = _with_catalog_btn(reply_markup)
  try:
    bot.edit_message_text(
        text, chat_id, message_id, parse_mode="HTML", reply_markup=kb
    )
  except Exception:
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=kb)


def _build_variants_manager_ui(item_id, item, notice=None):
  variants = get_item_color_variants(item_id, item)
  lines = [
      f"🎨 <b>Базовые цвета товара:</b> {escape_html(item.get('name'))}\n"
  ]
  if notice:
    lines.append(f"<i>{escape_html(notice)}</i>\n")
  if variants:
    colors_with_circles = ", ".join(
        f"{get_color_circle(v)} {v}" for v in variants
    )
    lines.append(
        "Выбранные цвета (нажми, чтобы убрать): <b>"
        + escape_html(colors_with_circles)
        + "</b>"
    )
  else:
    lines.append("Базовые цвета пока не добавлены.")

  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  for idx, v in enumerate(variants):
    markup.add(
        telebot.types.InlineKeyboardButton(
            f"🗑 {get_color_circle(v)} {v}", callback_data=f"var_del_{item_id}_{idx}"
        )
    )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "➕ Добавить цвет / список", callback_data=f"var_add_{item_id}"
      ),
      telebot.types.InlineKeyboardButton(
          "🔙 К редактированию", callback_data=f"edit_item_{item_id}"
      ),
  )
  return "\n".join(lines), markup


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("var_menu_")
    and call.from_user.id == ADMIN_ID
)
def admin_variants_menu(call):
  item_id = call.data.replace("var_menu_", "", 1)
  bot.answer_callback_query(call.id)
  products = load_products()
  item = products.get(item_id)
  if not item:
    bot.send_message(call.message.chat.id, "❌ Товар не найден.")
    return
  text, markup = _build_variants_manager_ui(item_id, item)
  send_or_edit_admin_prompt(
      call.message.chat.id, call.message.message_id, text, markup
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("var_del_")
    and call.from_user.id == ADMIN_ID
)
def admin_variants_delete(call):
  rest = call.data.replace("var_del_", "", 1)
  if "_" not in rest:
    return
  item_id, idx_str = rest.rsplit("_", 1)
  if not idx_str.isdigit():
    return
  idx = int(idx_str)

  products = load_products()
  item = products.get(item_id)
  if not item:
    bot.answer_callback_query(call.id, "Товар не найден")
    return

  variants = get_item_color_variants(item_id, item)
  if 0 <= idx < len(variants):
    removed = variants.pop(idx)
    set_item_color_variants(item_id, variants)
    bot.answer_callback_query(call.id, f"Убрал «{removed}»")
    text, markup = _build_variants_manager_ui(
        item_id, item, notice=f"Удалён цвет: {removed}"
    )
    send_or_edit_admin_prompt(
        call.message.chat.id, call.message.message_id, text, markup
    )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("var_add_")
    and call.from_user.id == ADMIN_ID
)
def admin_variants_add_prompt(call):
  item_id = call.data.replace("var_add_", "", 1)
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  admin_states[chat_id] = {
      "step": "add_color_variant",
      "item_id": item_id,
      "msg_id": call.message.message_id,
  }
  send_or_edit_admin_prompt(
      chat_id,
      call.message.message_id,
      "✍️ Введи один цвет или несколько через запятую (например:"
      " <code>черный, красный, оранжевый, песочный, зеленый, сиреневый, синий,"
      " серый</code>) или нажми «⏭ Пропустить»:",
      _skip_markup(f"var_skip_{item_id}"),
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("var_skip_")
    and call.from_user.id == ADMIN_ID
)
def admin_variants_skip(call):
  item_id = call.data.replace("var_skip_", "", 1)
  bot.answer_callback_query(call.id, "Пропущено")
  admin_states.pop(call.message.chat.id, None)
  products = load_products()
  if item_id in products:
    text, markup = _render_product_edit_menu_data(
        item_id, products=products, notice="Пропущено"
    )
    if text:
      send_or_edit_admin_prompt(
          call.message.chat.id, call.message.message_id, text, markup
      )


@bot.message_handler(
    func=lambda msg: msg.chat.id in admin_states
    and admin_states[msg.chat.id].get("step") == "add_color_variant"
    and msg.from_user.id == ADMIN_ID
)
def admin_variants_save_new(message):
  chat_id = message.chat.id
  raw = (message.text or "").strip()
  if not raw:
    return
  item_id = admin_states[chat_id]["item_id"]

  if raw.lower() in ("/cancel", "отмена") or is_empty_criterion(raw):
    clear_user_states(chat_id)
    products = load_products()
    if item_id and item_id in products:
      text, markup = _build_variants_manager_ui(item_id, products[item_id])
      bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)
    return

  clear_user_states(chat_id)
  products = load_products()
  item = products.get(item_id)
  if not item:
    bot.send_message(chat_id, "❌ Товар не найден.")
    return

  added_names = _parse_variants_raw(raw)
  variants = get_item_color_variants(item_id, item)
  existing_lower = {v.lower() for v in variants}
  for name in added_names:
    if name.lower() not in existing_lower:
      variants.append(name)
      existing_lower.add(name.lower())
  set_item_color_variants(item_id, variants)

  text, markup = _build_variants_manager_ui(
      item_id,
      item,
      notice=f"Добавлено цветов: {', '.join(added_names)}",
  )
  bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("del_item_")
    and call.from_user.id == ADMIN_ID
)
def admin_delete_item(call):
  item_id = call.data.replace("del_item_", "")
  products_before = load_products()
  deleted_cat = (products_before.get(item_id) or {}).get("category")
  try:
    url = f"{SUPABASE_URL}/rest/v1/products?id=eq.{item_id}"
    res = requests.delete(url, headers=HEADERS, timeout=8)
    if res.status_code in [200, 204]:
      local_map = _load_local_variants()
      if item_id in local_map:
        del local_map[item_id]
        _save_local_variants(local_map)
      bot.answer_callback_query(call.id, "🗑 Товар удален!")
      if deleted_cat and deleted_cat in CATEGORIES:
        _render_catalog_card(
            call.message.chat.id,
            call.message.message_id,
            call.from_user.id,
            deleted_cat,
            0,
        )
      else:
        picker_txt, picker_kb = _build_edit_picker_ui(notice="Товар удалён.")
        send_or_edit_admin_prompt(
            call.message.chat.id, call.message.message_id, picker_txt, picker_kb
        )
    else:
      bot.answer_callback_query(call.id, "❌ Не удалось удалить товар.")
  except Exception as e:
    bot.answer_callback_query(call.id, f"❌ Ошибка: {e}")


def _render_product_edit_menu_data(item_id, products=None, notice=None):
  p_map = products if products is not None else load_products()
  item = p_map.get(item_id)
  if not item:
    return None, None
  variants = get_item_color_variants(item_id, item)
  vars_str = ", ".join(variants) if variants else "нет"
  price_txt = (
      f"{escape_html(item.get('price'))} ₽"
      if item.get("price") is not None
      else "<i>не задана</i>"
  )
  mat_txt = (
      escape_html(item.get("material"))
      if not is_empty_criterion(item.get("material"))
      else "<i>не задан</i>"
  )
  mean_txt = (
      escape_html(item.get("meaning"))
      if not is_empty_criterion(item.get("meaning"))
      else "<i>не задано</i>"
  )
  time_txt = (
      escape_html(item.get("time"))
      if not is_empty_criterion(item.get("time"))
      else "<i>не задан</i>"
  )

  markup = telebot.types.InlineKeyboardMarkup(row_width=2)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "📝 Название", callback_data=f"edit_field_name_{item_id}"
      ),
      telebot.types.InlineKeyboardButton(
          "💵 Цена", callback_data=f"edit_field_price_{item_id}"
      ),
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🧵 Материал", callback_data=f"edit_field_material_{item_id}"
      ),
      telebot.types.InlineKeyboardButton(
          "🔮 Значение", callback_data=f"edit_field_meaning_{item_id}"
      ),
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "⏱ Срок", callback_data=f"edit_field_time_{item_id}"
      ),
      telebot.types.InlineKeyboardButton(
          "🖼 Фото", callback_data=f"edit_field_photo_{item_id}"
      ),
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🎨 Цвета и сочетания", callback_data=f"var_menu_{item_id}"
      )
  )

  notice_block = f"<i>{escape_html(notice)}</i>\n\n" if notice else ""
  text = (
      f"✏️ <b>Редактирование товара:</b> {escape_html(item.get('name'))}\n"
      f"{notice_block}"
      f"💵 Цена: {price_txt}\n"
      f"🧵 Материал: {mat_txt}\n"
      f"🔮 Значение: {mean_txt}\n"
      f"🎨 Базовые цвета: <b>{escape_html(vars_str)}</b>\n"
      f"⏱ Срок: {time_txt}\n\n"
      f"Что именно ты хочешь изменить?"
  )
  return text, markup


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("edit_item_")
    and call.from_user.id == ADMIN_ID
)
def admin_edit_item_start(call):
  item_id = call.data.replace("edit_item_", "", 1)
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id

  products = load_products()
  if item_id not in products:
    bot.send_message(chat_id, "❌ Товар не найден в базе.")
    return

  admin_states[chat_id] = {
      "step": "edit_field",
      "item_id": item_id,
      "msg_id": call.message.message_id,
  }
  text, markup = _render_product_edit_menu_data(item_id, products=products)
  send_or_edit_admin_prompt(chat_id, call.message.message_id, text, markup)


def _apply_product_field_update(
    chat_id, item_id, field, val, message_id=None, notice="Сохранено"
):
  try:
    url = f"{SUPABASE_URL}/rest/v1/products?id=eq.{item_id}"
    payload = {field: val}
    res = requests.patch(url, headers=HEADERS, json=payload, timeout=8)
    if res.status_code in [200, 204]:
      clear_user_states(chat_id)
      products = load_products()
      text, markup = _render_product_edit_menu_data(
          item_id, products=products, notice=notice
      )
      if text:
        if message_id:
          send_or_edit_admin_prompt(chat_id, message_id, text, markup)
        else:
          bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)
      return
    bot.send_message(chat_id, f"❌ Ошибка обновления: {res.text}")
  except Exception as e:
    bot.send_message(chat_id, f"❌ Ошибка: {e}")


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("edit_clear_")
    and call.from_user.id == ADMIN_ID
)
def admin_edit_clear_field(call):
  rest = call.data.replace("edit_clear_", "", 1)
  if "_" not in rest:
    return
  field, item_id = rest.split("_", 1)
  if field not in EDITABLE_FIELD_LABELS or field == "name":
    return
  bot.answer_callback_query(call.id, "Пропущено")
  _apply_product_field_update(
      call.message.chat.id,
      item_id,
      field,
      None,
      message_id=call.message.message_id,
      notice="Поле пропущено / очищено",
  )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("edit_field_")
    and call.from_user.id == ADMIN_ID
)
def admin_edit_field_choose(call):
  bot.answer_callback_query(call.id)
  rest = call.data.replace("edit_field_", "", 1)
  if "_" not in rest:
    return
  field, item_id = rest.split("_", 1)
  if field not in EDITABLE_FIELD_LABELS:
    return

  chat_id = call.message.chat.id
  admin_states[chat_id] = {
      "step": "save_edit",
      "item_id": item_id,
      "field": field,
      "msg_id": call.message.message_id,
  }
  field_label = EDITABLE_FIELD_LABELS[field]
  markup = telebot.types.InlineKeyboardMarkup(row_width=1)
  if field != "name":
    markup.add(
        telebot.types.InlineKeyboardButton(
            "⏭ Пропустить",
            callback_data=f"edit_clear_{field}_{item_id}",
        )
    )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🔙 Назад к товару", callback_data=f"edit_item_{item_id}"
      )
  )

  if field == "photo":
    text = (
        "📸 Пришли <b>новое фото</b> для этого товара или нажми"
        " «⏭ Пропустить»:"
    )
  else:
    skip_hint = " или нажми «⏭ Пропустить»" if field != "name" else ""
    text = (
        f"✍️ Введи новое значение для поля <b>{escape_html(field_label)}</b>"
        f"{skip_hint}:"
    )
  send_or_edit_admin_prompt(chat_id, call.message.message_id, text, markup)


@bot.message_handler(
    content_types=["photo", "text"],
    func=lambda msg: msg.chat.id in admin_states
    and admin_states[msg.chat.id].get("step") == "save_edit"
    and msg.from_user.id == ADMIN_ID,
)
def admin_save_edited_field(message):
  chat_id = message.chat.id
  state = admin_states[chat_id]
  item_id = state["item_id"]
  field = state["field"]
  msg_id = state.get("msg_id")

  if message.text and message.text.strip().lower() in ("/cancel", "отмена"):
    clear_user_states(chat_id)
    text, markup = _render_product_edit_menu_data(
        item_id, notice="Редактирование отменено"
    )
    if text:
      bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup)
    return

  if field == "photo":
    if message.photo:
      val = message.photo[-1].file_id
    elif message.text and is_empty_criterion(message.text):
      val = None
    else:
      bot.send_message(
          chat_id,
          "❌ Пришли картинку или нажми «⏭ Пропустить».",
          reply_markup=_skip_markup(f"edit_clear_photo_{item_id}"),
      )
      return
  else:
    if not message.text or not message.text.strip():
      bot.send_message(chat_id, "❌ Значение не может быть пустым.")
      return
    raw_val = message.text.strip()
    if field != "name" and is_empty_criterion(raw_val):
      val = None
    elif field == "price":
      cleaned = raw_val.replace("₽", "").replace(" ", "")
      try:
        val = int(cleaned)
      except ValueError:
        bot.send_message(
            chat_id,
            "❌ Цена должна быть числом. Попробуй еще раз или нажми"
            " «⏭ Пропустить»:",
            reply_markup=_skip_markup(f"edit_clear_price_{item_id}"),
        )
        return
    else:
      val = raw_val

  _apply_product_field_update(chat_id, item_id, field, val, message_id=msg_id)


@bot.callback_query_handler(func=lambda call: call.data == "catalog")
def open_catalog(call):
  bot.answer_callback_query(call.id)
  clear_user_states(call.message.chat.id)
  markup = telebot.types.InlineKeyboardMarkup()

  markup.add(
      telebot.types.InlineKeyboardButton(
          "Браслеты", callback_data="cat_bracelets_0"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "Брелоки / Темляки", callback_data="cat_lanyards_0"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "Бусины, фигурки", callback_data="cat_beads_0"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🔮 Рунные наборы", callback_data="runes_menu"
      )
  )

  markup.add(
      telebot.types.InlineKeyboardButton(
          "🛒 Корзина", callback_data="view_cart"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🔙 Главное меню", callback_data="main_menu"
      )
  )

  text = "🛍 Выбери категорию товаров:"
  try:
    bot.edit_message_text(
        text, call.message.chat.id, call.message.message_id, reply_markup=markup
    )
  except Exception:
    bot.send_message(call.message.chat.id, text, reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data == "runes_menu")
def open_runes_menu(call):
  bot.answer_callback_query(call.id)
  markup = telebot.types.InlineKeyboardMarkup()
  markup.add(
      telebot.types.InlineKeyboardButton(
          "📦 Полный набор", callback_data="cat_runes_set_0"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🪄 Отдельные руны", callback_data="cat_runes_single_0"
      )
  )
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🔙 К категориям", callback_data="catalog"
      )
  )

  text = "🔮 Выберите раздел рун:"
  try:
    bot.edit_message_text(
        text, call.message.chat.id, call.message.message_id, reply_markup=markup
    )
  except Exception:
    bot.send_message(call.message.chat.id, text, reply_markup=markup)


def _render_catalog_card(chat_id, message_id, from_user_id, cat_key, index):
  products = load_products()
  cat_items = get_category_items(products, cat_key)
  markup = telebot.types.InlineKeyboardMarkup(row_width=2)

  if not cat_items:
    text = (
        f"📁 Категория: {CATEGORIES.get(cat_key, 'Товары')}\n\nВ этой"
        " категории пока нет товаров."
    )
    if cat_key == "bracelets":
      markup.add(
          telebot.types.InlineKeyboardButton(
              "🪡 Собрать кастомный браслет", callback_data="custom_bracelet"
          )
      )
    elif cat_key == "lanyards":
      markup.add(
          telebot.types.InlineKeyboardButton(
              "🔪 Собрать кастомный темляк / брелок",
              callback_data="custom_lanyard",
          )
      )
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🛒 Корзина", callback_data="view_cart"
        )
    )
    if "runes" in cat_key:
      markup.add(
          telebot.types.InlineKeyboardButton(
              "🔙 К рунам", callback_data="runes_menu"
          )
      )
    else:
      markup.add(
          telebot.types.InlineKeyboardButton(
              "🔙 К категориям", callback_data="catalog"
          )
      )
    try:
      bot.edit_message_text(text, chat_id, message_id, reply_markup=markup)
    except Exception:
      bot.send_message(chat_id, text, reply_markup=markup)
    return

  total_items = len(cat_items)
  index = index % total_items
  item_id, item = cat_items[index]
  sid = str(item_id)

  name = item.get("name", "Товар")
  price = item.get("price")
  material = (
      None
      if is_empty_criterion(item.get("material"))
      else str(item.get("material")).strip()
  )
  meaning = (
      None
      if is_empty_criterion(item.get("meaning"))
      else str(item.get("meaning")).strip()
  )
  time_val = (
      None
      if is_empty_criterion(item.get("time"))
      else str(item.get("time")).strip()
  )
  current_photo = item.get("photo")

  base_colors = get_base_colors_for_item(item_id, item)
  active_color_key = (chat_id, sid, "active_base")
  active_base = user_selected_colors.get(active_color_key)
  if active_base and active_base.lower() not in {
      c.lower() for c in base_colors
  }:
    active_base = None
    user_selected_colors.pop(active_color_key, None)

  chosen_variant = user_selected_colors.get((chat_id, sid))

  material_str = f"🧵 Материал: {material}\n" if material else ""
  meaning_str = f"🔮 Значение: {meaning}\n" if meaning else ""
  price_str = f"💵 Цена: {price} ₽\n" if price is not None else ""
  time_str = f"⏱ Срок изготовления: {time_val}\n" if time_val else ""

  if len(base_colors) > 1:
    if chosen_variant:
      variant_str = f"🎨 Выбрано: {chosen_variant}\n"
    elif active_base:
      variant_str = (
          f"🎨 Выбран цвет: {get_color_circle(active_base)} {active_base}"
          " — выбери одиночный или сочетание\n"
      )
    else:
      variant_str = f"🎨 Доступно цветов: {len(base_colors)}\n"
  elif len(base_colors) == 1:
    only_c = base_colors[0]
    variant_str = f"🎨 Цвет: {get_color_circle(only_c)} {only_c}\n"
  else:
    variant_str = ""

  text = (
      f"📌 {name}\n\n"
      f"{material_str}"
      f"{variant_str}"
      f"{meaning_str}"
      f"{price_str}"
      f"{time_str}"
  ).rstrip()

  per_row = 2
  items_per_page = COMBO_ROWS_PER_PAGE * per_row

  if len(base_colors) > 1 and active_base:
    single_opt, pair_opts = build_color_submenu_options(
        base_colors, active_base
    )
    single_picked = chosen_variant == single_opt["value"]
    single_btn_text = (
        f"✅ {single_opt['label']}" if single_picked else single_opt["label"]
    )
    markup.add(
        telebot.types.InlineKeyboardButton(
            single_btn_text,
            callback_data=f"cpick|{cat_key}|{index}|single",
        )
    )

    total_pair_pages = max(1, math.ceil(len(pair_opts) / items_per_page))
    page_key = (chat_id, sid, f"sub_{active_base.lower()}")
    pair_page = user_color_pages.get(page_key, 0)
    pair_page = max(0, min(pair_page, total_pair_pages - 1))
    user_color_pages[page_key] = pair_page

    start_idx = pair_page * items_per_page
    end_idx = min(start_idx + items_per_page, len(pair_opts))
    page_pairs = pair_opts[start_idx:end_idx]

    for row_start in range(0, len(page_pairs), per_row):
      row_btns = []
      for offset, p_obj in enumerate(page_pairs[row_start : row_start + per_row]):
        global_idx = start_idx + row_start + offset
        is_picked = p_obj["value"] == chosen_variant
        btn_text = f"✅ {p_obj['label']}" if is_picked else p_obj["label"]
        row_btns.append(
            telebot.types.InlineKeyboardButton(
                btn_text,
                callback_data=f"cpick|{cat_key}|{index}|pair_{global_idx}",
            )
        )
      markup.row(*row_btns)

    if total_pair_pages > 1:
      prev_page = (pair_page - 1) % total_pair_pages
      next_page = (pair_page + 1) % total_pair_pages
      markup.row(
          telebot.types.InlineKeyboardButton(
              "⬅️ Назад",
              callback_data=f"cpage|{cat_key}|{index}|sub_{prev_page}",
          ),
          telebot.types.InlineKeyboardButton(
              "Вперед ➡️",
              callback_data=f"cpage|{cat_key}|{index}|sub_{next_page}",
          ),
      )

    markup.add(
        telebot.types.InlineKeyboardButton(
            "🔙 К выбору цвета",
            callback_data=f"cpick|{cat_key}|{index}|back",
        )
    )

  elif len(base_colors) > 1:
    total_base_pages = max(1, math.ceil(len(base_colors) / items_per_page))
    page_key = (chat_id, sid, "base")
    base_page = user_color_pages.get(page_key, 0)
    base_page = max(0, min(base_page, total_base_pages - 1))
    user_color_pages[page_key] = base_page

    start_idx = base_page * items_per_page
    end_idx = min(start_idx + items_per_page, len(base_colors))
    page_colors = base_colors[start_idx:end_idx]

    for row_start in range(0, len(page_colors), per_row):
      row_btns = []
      for offset, c_name in enumerate(
          page_colors[row_start : row_start + per_row]
      ):
        global_idx = start_idx + row_start + offset
        circle = get_color_circle(c_name)
        prefix = (
            "✅ "
            if chosen_variant and c_name.lower() in chosen_variant.lower()
            else ""
        )
        row_btns.append(
            telebot.types.InlineKeyboardButton(
                f"{prefix}{circle} {c_name}",
                callback_data=f"cpick|{cat_key}|{index}|base_{global_idx}",
            )
        )
      markup.row(*row_btns)

    if total_base_pages > 1:
      prev_page = (base_page - 1) % total_base_pages
      next_page = (base_page + 1) % total_base_pages
      markup.row(
          telebot.types.InlineKeyboardButton(
              "⬅️ Назад",
              callback_data=f"cpage|{cat_key}|{index}|base_{prev_page}",
          ),
          telebot.types.InlineKeyboardButton(
              "Вперед ➡️",
              callback_data=f"cpage|{cat_key}|{index}|base_{next_page}",
          ),
      )

  markup.add(
      telebot.types.InlineKeyboardButton(
          "🛒 Добавить в корзину", callback_data=f"cart_add_{item_id}"
      )
  )
  if cat_key == "bracelets":
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🪡 Собрать кастомный браслет", callback_data="custom_bracelet"
        )
    )
  elif cat_key == "lanyards":
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🔪 Собрать кастомный темляк / брелок",
            callback_data="custom_lanyard",
        )
    )

  if from_user_id == ADMIN_ID:
    markup.add(
        telebot.types.InlineKeyboardButton(
            "✏️ Редактировать", callback_data=f"edit_item_{item_id}"
        ),
        telebot.types.InlineKeyboardButton(
            "❌ Удалить", callback_data=f"del_item_{item_id}"
        ),
    )

  nav_buttons = [
      telebot.types.InlineKeyboardButton(
          "⬅️ Назад", callback_data=f"cat_{cat_key}_{index - 1}"
      ),
      telebot.types.InlineKeyboardButton(
          "Вперед ➡️", callback_data=f"cat_{cat_key}_{index + 1}"
      ),
  ]
  markup.row(*nav_buttons)
  markup.add(
      telebot.types.InlineKeyboardButton(
          "🛒 Корзина", callback_data="view_cart"
      )
  )
  if "runes" in cat_key:
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🔙 К рунам", callback_data="runes_menu"
        )
    )
  else:
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🔙 К категориям", callback_data="catalog"
        )
    )

  try:
    if current_photo:
      media = telebot.types.InputMediaPhoto(current_photo, caption=text)
      bot.edit_message_media(media, chat_id, message_id, reply_markup=markup)
    else:
      bot.edit_message_text(text, chat_id, message_id, reply_markup=markup)
  except Exception:
    try:
      bot.delete_message(chat_id, message_id)
    except Exception:
      pass
    if current_photo:
      bot.send_photo(chat_id, current_photo, caption=text, reply_markup=markup)
    else:
      bot.send_message(chat_id, text, reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data.startswith("cpage|"))
def on_combo_page_turn(call):
  parts = call.data.split("|")
  if len(parts) != 4:
    bot.answer_callback_query(call.id)
    return
  _, cat_key, idx_str, page_token = parts
  if not idx_str.lstrip("-").isdigit() or "_" not in page_token:
    bot.answer_callback_query(call.id)
    return

  kind, p_str = page_token.split("_", 1)
  if not p_str.isdigit():
    bot.answer_callback_query(call.id)
    return

  index = int(idx_str)
  target_page = int(p_str)
  products = load_products()
  cat_items = get_category_items(products, cat_key)
  if not cat_items:
    bot.answer_callback_query(call.id)
    return

  item_id, item = cat_items[index % len(cat_items)]
  sid = str(item_id)
  chat_id = call.message.chat.id

  if kind == "base":
    user_color_pages[(chat_id, sid, "base")] = max(0, target_page)
  elif kind == "sub":
    active_base = user_selected_colors.get((chat_id, sid, "active_base"))
    if active_base:
      user_color_pages[(chat_id, sid, f"sub_{active_base.lower()}")] = max(
          0, target_page
      )

  bot.answer_callback_query(call.id)
  _render_catalog_card(
      chat_id, call.message.message_id, call.from_user.id, cat_key, index
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cpick|"))
def on_pick_color_combination(call):
  parts = call.data.split("|")
  if len(parts) != 4:
    bot.answer_callback_query(call.id)
    return
  _, cat_key, idx_str, action = parts
  if not idx_str.lstrip("-").isdigit():
    bot.answer_callback_query(call.id)
    return

  index = int(idx_str)
  products = load_products()
  cat_items = get_category_items(products, cat_key)
  if not cat_items:
    bot.answer_callback_query(call.id)
    return

  item_id, item = cat_items[index % len(cat_items)]
  sid = str(item_id)
  chat_id = call.message.chat.id
  base_colors = get_base_colors_for_item(item_id, item)

  if action == "back":
    user_selected_colors.pop((chat_id, sid, "active_base"), None)
    bot.answer_callback_query(call.id)
    _render_catalog_card(
        chat_id, call.message.message_id, call.from_user.id, cat_key, index
    )
    return

  if action.startswith("base_"):
    c_str = action.replace("base_", "", 1)
    if c_str.isdigit() and int(c_str) < len(base_colors):
      picked_base = base_colors[int(c_str)]
      user_selected_colors[(chat_id, sid, "active_base")] = picked_base
      user_color_pages[(chat_id, sid, f"sub_{picked_base.lower()}")] = 0
      bot.answer_callback_query(call.id, f"Цвет: {picked_base}")
      _render_catalog_card(
          chat_id, call.message.message_id, call.from_user.id, cat_key, index
      )
    else:
      bot.answer_callback_query(call.id)
    return

  active_base = user_selected_colors.get((chat_id, sid, "active_base"))
  if not active_base:
    bot.answer_callback_query(call.id)
    return

  single_opt, pair_opts = build_color_submenu_options(base_colors, active_base)

  if action == "single":
    user_selected_colors[(chat_id, sid)] = single_opt["value"]
    bot.answer_callback_query(call.id, f"Выбрано: {single_opt['label']}")
    _render_catalog_card(
        chat_id, call.message.message_id, call.from_user.id, cat_key, index
    )
    return

  if action.startswith("pair_"):
    p_str = action.replace("pair_", "", 1)
    if p_str.isdigit() and int(p_str) < len(pair_opts):
      chosen = pair_opts[int(p_str)]
      user_selected_colors[(chat_id, sid)] = chosen["value"]
      bot.answer_callback_query(call.id, f"Выбрано: {chosen['label']}")
      _render_catalog_card(
          chat_id, call.message.message_id, call.from_user.id, cat_key, index
      )
      return

  bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data.startswith("cat_"))
def view_category_item(call):
  bot.answer_callback_query(call.id)
  parts = call.data.split("_")
  if parts[1] == "runes" and parts[2] in ["set", "single"]:
    cat_key = f"{parts[1]}_{parts[2]}"
    index = int(parts[3])
  else:
    cat_key = parts[1]
    index = int(parts[2])

  _render_catalog_card(
      call.message.chat.id,
      call.message.message_id,
      call.from_user.id,
      cat_key,
      index,
  )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cart_add_"))
def add_to_cart(call):
  item_id = str(call.data.replace("cart_add_", "", 1))
  products = load_products()
  item = products.get(item_id)
  if not item:
    bot.answer_callback_query(call.id, "❌ Товар не найден.")
    return

  chat_id = call.message.chat.id
  chosen_variant = user_selected_colors.get((chat_id, item_id))
  base_colors = get_base_colors_for_item(item_id, item)
  allowed_values = set(base_colors)
  for bc in base_colors:
    _, p_opts = build_color_submenu_options(base_colors, bc)
    for po in p_opts:
      allowed_values.add(po["value"])
  if chosen_variant and chosen_variant not in allowed_values:
    chosen_variant = None

  cart_item = dict(item)
  if cart_item.get("price") is None:
    cart_item["price"] = 0
  if chosen_variant:
    cart_item["name"] = f"{item.get('name')} [{chosen_variant}]"
    cart_item["selected_color"] = chosen_variant

  if chat_id not in user_carts:
    user_carts[chat_id] = []
  user_carts[chat_id].append(cart_item)
  msg_suffix = f" ({chosen_variant})" if chosen_variant else ""
  bot.answer_callback_query(call.id, f"✅ Добавлено в корзину{msg_suffix}!")


@bot.callback_query_handler(func=lambda call: call.data == "view_cart")
def view_cart(call):
  bot.answer_callback_query(call.id)
  chat_id = call.message.chat.id
  cart = user_carts.get(chat_id, [])
  markup = telebot.types.InlineKeyboardMarkup()

  if not cart:
    text = "🛒 Ваша корзина пуста."
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🛍 В каталог", callback_data="catalog"
        )
    )
  else:
    text = "🛒 Ваш заказ:\n\n"
    total = 0
    for idx, item in enumerate(cart):
      p = item.get("price")
      p_txt = f"{p} ₽" if p is not None else "по договорённости"
      text += f"{idx + 1}. {item.get('name')} — {p_txt}\n"
      total += int(p or 0)
    text += f"\n💰 Итого: {total} ₽"
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🚀 Оформить заказ", callback_data="checkout"
        )
    )
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🗑 Очистить корзину", callback_data="clear_cart"
        )
    )
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🛍 В каталог", callback_data="catalog"
        )
    )

  markup.add(
      telebot.types.InlineKeyboardButton(
          "🔙 Главное меню", callback_data="main_menu"
      )
  )
  try:
    bot.edit_message_text(
        text, chat_id, call.message.message_id, reply_markup=markup
    )
  except Exception:
    bot.send_message(chat_id, text, reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data == "clear_cart")
def clear_cart(call):
  user_carts[call.message.chat.id] = []
  view_cart(call)


@bot.callback_query_handler(func=lambda call: call.data == "checkout")
def checkout_order(call):
  bot.answer_callback_query(call.id)
  message = call.message
  chat_id = message.chat.id
  cart = user_carts.get(chat_id, [])
  if not cart:
    return

  real_user = call.from_user

  bracelet_indices = []
  for idx, item in enumerate(cart):
    cat = str(item.get("category", "")).lower()
    name = str(item.get("name", "")).lower()
    if cat == "bracelets_custom" or (
        "запястье:" not in name
        and ("браслет" in cat or "bracelet" in cat or "браслет" in name)
    ):
      bracelet_indices.append(idx)

  if bracelet_indices:
    checkout_states[chat_id] = {
        "cart": cart,
        "indices": bracelet_indices,
        "current_idx": 0,
        "message_id": message.message_id,
        "user": real_user,
    }
    ask_next_wrist_size(chat_id)
  else:
    finalize_direct_order(chat_id, real_user, cart, message.message_id)


def ask_next_wrist_size(chat_id):
  state = checkout_states.get(chat_id)
  if not state:
    return

  current_item_index = state["indices"][state["current_idx"]]
  item_name = state["cart"][current_item_index].get("name", "Браслет")

  text = (
      f"📏 Введите размер запястья для товара:\n*{item_name}* (например, 18"
      " см):"
  )
  markup = telebot.types.InlineKeyboardMarkup()
  markup.add(
      telebot.types.InlineKeyboardButton(
          "❌ Отмена", callback_data="view_cart"
      )
  )

  try:
    bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=markup)
  except Exception:
    pass


@bot.message_handler(func=lambda msg: msg.chat.id in checkout_states)
def process_wrist_size_input(message):
  chat_id = message.chat.id
  size_text = message.text.strip()

  if size_text == "🕷 Запустить Храм Паука" or size_text.startswith("/"):
    clear_user_states(chat_id)
    return

  state = checkout_states[chat_id]
  current_item_index = state["indices"][state["current_idx"]]

  state["cart"][current_item_index]["name"] += f" (Запястье: {size_text})"
  state["current_idx"] += 1

  if state["current_idx"] < len(state["indices"]):
    ask_next_wrist_size(chat_id)
  else:
    cart = state["cart"]
    user_info = state.get("user") or message.from_user
    clear_user_states(chat_id)

    order_id = get_next_order_number()
    total = sum(int(item.get("price") or 0) for item in cart)
    save_order_to_db(order_id, chat_id, cart, total)

    bot.send_message(
        chat_id,
        f"✅ Заказ №{order_id} успешно оформлен! Мастер принял его в работу.",
        reply_markup=get_reply_markup(user_info.id),
    )
    show_main_menu(chat_id, user_id=user_info.id)
    send_order_to_admin(order_id, chat_id, user_info, cart, total)
    user_carts[chat_id] = []


def finalize_direct_order(chat_id, user_obj, cart, message_id=None):
  order_id = get_next_order_number()
  total = sum(int(item.get("price") or 0) for item in cart)
  user_id = getattr(user_obj, "id", chat_id)

  save_order_to_db(order_id, chat_id, cart, total)

  client_text = (
      f"✅ Заказ №{order_id} успешно оформлен! Мастер принял его в работу."
  )
  try:
    if message_id:
      bot.edit_message_text(client_text, chat_id, message_id)
    else:
      bot.send_message(
          chat_id, client_text, reply_markup=get_reply_markup(user_id)
      )
    show_main_menu(chat_id, user_id=user_id)
  except Exception:
    bot.send_message(
        chat_id, client_text, reply_markup=get_reply_markup(user_id)
    )
    show_main_menu(chat_id, user_id=user_id)

  send_order_to_admin(order_id, chat_id, user_obj, cart, total)
  user_carts[chat_id] = []


@bot.callback_query_handler(func=lambda call: call.data.startswith("ready_"))
def mark_order_ready(call):
  bot.answer_callback_query(call.id, "Статус обновлен!")
  parts = call.data.split("_")
  order_id = parts[1]
  client_id = parts[2]

  update_order_status_in_db(order_id, "ready")

  try:
    bot.send_message(
        int(client_id),
        (
            f"🎉 Заказ №{order_id} готов! Скоро свяжусь с тобой по деталям"
            " получения."
        ),
    )
  except Exception as e:
    print(f"Не удалось отправить уведомление клиенту: {e}")

  try:
    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(
        telebot.types.InlineKeyboardButton("✅ Выполнено", callback_data="noop")
    )
    bot.edit_message_reply_markup(
        call.message.chat.id, call.message.message_id, reply_markup=markup
    )
  except Exception as e:
    print(f"Ошибка изменения кнопки у админа: {e}")


if __name__ == "__main__":
  bot.remove_webhook()
  reset_menu_button()
  threading.Thread(target=autopost_scheduler_loop, daemon=True).start()
  print("Бот Храм Паука запущен в режиме polling...")
  while True:
    try:
      bot.infinity_polling(
          skip_pending=True, timeout=20, long_polling_timeout=20
      )
    except Exception as e:
      print(f"Ошибка polling, перезапуск через 3 сек: {e}")
      time.sleep(3)
