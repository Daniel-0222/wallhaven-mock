"""
Seed data generator for wallhaven mock site.
Generates realistic wallpaper browsing data.
"""

import random
import json
from datetime import datetime, timedelta
from models import get_db, init_db, drop_all

# Seed for reproducibility
random.seed(42)

RESOLUTIONS = [
    (1920, 1080),
    (2560, 1440),
    (3840, 2160),
    (1920, 1200),
    (2560, 1600),
    (3440, 1440),
    (1366, 768),
    (1680, 1050),
    (2560, 1080),
    (5120, 2880),
]

CATEGORIES = ['general', 'anime', 'people']
PURITIES = ['sfw', 'sketchy']

TAGS_DATA = [
    ('nature', 'nature'),
    ('landscape', 'nature'),
    ('mountains', 'nature'),
    ('ocean', 'nature'),
    ('forest', 'nature'),
    ('sunset', 'nature'),
    ('sky', 'nature'),
    ('flowers', 'nature'),
    ('trees', 'nature'),
    ('lake', 'nature'),
    ('waterfall', 'nature'),
    ('snow', 'nature'),
    ('desert', 'nature'),
    ('city', 'urban'),
    ('architecture', 'urban'),
    ('night city', 'urban'),
    ('street', 'urban'),
    ('buildings', 'urban'),
    ('cyberpunk', 'urban'),
    ('space', 'science'),
    ('planets', 'science'),
    ('galaxy', 'science'),
    ('nebula', 'science'),
    ('stars', 'science'),
    ('astronaut', 'science'),
    ('anime girl', 'anime'),
    ('manga', 'anime'),
    ('kawaii', 'anime'),
    ('anime boy', 'anime'),
    ('studio ghibli', 'anime'),
    ('mecha', 'anime'),
    ('fantasy', 'anime'),
    ('abstract', 'art'),
    ('minimal', 'art'),
    ('geometric', 'art'),
    ('digital art', 'art'),
    ('painting', 'art'),
    ('illustration', 'art'),
    ('gradient', 'art'),
    ('dark', 'mood'),
    ('moody', 'mood'),
    ('colorful', 'mood'),
    ('neon', 'mood'),
    ('retro', 'mood'),
    ('vintage', 'mood'),
    ('car', 'vehicles'),
    ('motorcycle', 'vehicles'),
    ('aircraft', 'vehicles'),
    ('animals', 'nature'),
    ('cat', 'nature'),
    ('dog', 'nature'),
    ('wolf', 'nature'),
    ('dragon', 'fantasy'),
    ('sword', 'fantasy'),
    ('castle', 'fantasy'),
    ('portrait', 'people'),
    ('model', 'people'),
    ('cosplay', 'people'),
    ('photography', 'general'),
]

USERNAMES = [
    'ArtisticVoid', 'PixelDreamer', 'WallpaperKing', 'NightOwl42',
    'CosmicDust', 'DigitalNomad', 'SkylineHunter', 'NeonVibes',
    'RetroWave', 'MinimalMind', 'AbstractSoul', 'NatureFreak',
    'CityExplorer', 'AnimeCollector',
]

COLLECTION_NAMES = [
    ('Nature Escapes', 'Beautiful natural landscapes and scenery'),
    ('Cyberpunk City', 'Neon-lit cityscapes and futuristic urbanism'),
    ('Anime Favorites', 'Best anime wallpapers collection'),
    ('Dark & Moody', 'Dark atmospheric wallpapers'),
    ('Space Odyssey', 'Cosmic and space-themed wallpapers'),
    ('Minimalist', 'Clean and minimal designs'),
    ('Fantasy World', 'Dragons, castles, and magical lands'),
    ('Desktop Rotation', 'My current desktop rotation'),
    ('Ultrawide Collection', 'Wallpapers for ultrawide monitors'),
    ('Cozy Vibes', 'Warm and cozy atmosphere wallpapers'),
]

HEX_COLORS = [
    '#1a1a2e', '#16213e', '#0f3460', '#e94560',
    '#533483', '#2c3e50', '#27ae60', '#f39c12',
    '#2980b9', '#8e44ad', '#c0392b', '#1abc9c',
    '#d35400', '#2ecc71', '#3498db', '#9b59b6',
    '#e74c3c', '#f1c40f', '#ecf0f1', '#34495e',
    '#00b894', '#6c5ce7', '#fd79a8', '#a29bfe',
    '#55a3e8', '#ff6b6b', '#feca57', '#48dbfb',
    '#ff9ff3', '#54a0ff', '#5f27cd', '#01a3a4',
]


def random_date_past_year():
    """Generate a random date within the past year."""
    days_ago = random.randint(0, 365)
    dt = datetime.now() - timedelta(days=days_ago)
    return dt.strftime('%Y-%m-%d %H:%M:%S')


def random_colors():
    """Generate a random list of 3-5 hex colors."""
    count = random.randint(3, 5)
    return json.dumps(random.sample(HEX_COLORS, count))


def generate_wallpaper_id(index):
    """Generate a wallhaven-style wallpaper ID like 'ab12cd'."""
    chars = '0123456789abcdefghijklmnopqrstuvwxyz'
    random.seed(42 + index)
    wid = ''.join(random.choice(chars) for _ in range(6))
    random.seed(42)  # Reset
    return wid


def seed_database():
    """Generate and insert all seed data."""
    drop_all()
    init_db()
    conn = get_db()
    cursor = conn.cursor()

    # Create users
    users = []
    for i, username in enumerate(USERNAMES):
        join_date = (datetime.now() - timedelta(days=random.randint(30, 730))).strftime('%Y-%m-%d')
        avatar_url = f"https://picsum.photos/seed/avatar{i}/150/150"
        cursor.execute(
            "INSERT INTO users (username, password_hash, avatar_url, join_date, uploads_count) VALUES (?, ?, ?, ?, ?)",
            (username, 'pbkdf2:sha256:mock', avatar_url, join_date, 0)
        )
        users.append(cursor.lastrowid)

    # Create tags
    tags = []
    for name, category in TAGS_DATA:
        cursor.execute(
            "INSERT INTO tags (name, category, wallpaper_count) VALUES (?, ?, ?)",
            (name, category, 0)
        )
        tags.append(cursor.lastrowid)

    # Create wallpapers
    wallpaper_ids = []
    # Generate unique IDs first
    id_set = set()
    for i in range(250):
        chars = '0123456789abcdefghijklmnopqrstuvwxyz'
        while True:
            wid = ''.join(random.choice(chars) for _ in range(6))
            if wid not in id_set:
                id_set.add(wid)
                break
        wallpaper_ids.append(wid)

    # Category distribution: 50% general, 30% anime, 20% people
    category_weights = [0.5, 0.3, 0.2]

    for i, wid in enumerate(wallpaper_ids):
        res = random.choice(RESOLUTIONS)
        width, height = res
        category = random.choices(CATEGORIES, weights=category_weights, k=1)[0]
        purity = random.choices(PURITIES, weights=[0.85, 0.15], k=1)[0]
        views = random.randint(100, 500000)
        favorites = int(views * random.uniform(0.001, 0.05))
        upload_date = random_date_past_year()
        uploader_id = random.choice(users)
        file_size = random.randint(500000, 15000000)
        colors = random_colors()
        seed_val = f"wall{i}"

        file_url = f"https://picsum.photos/seed/{seed_val}/{width}/{height}"
        thumbnail_url = f"https://picsum.photos/seed/{seed_val}/300/200"

        cursor.execute('''
            INSERT INTO wallpapers (id, file_url, thumbnail_url, resolution_width, resolution_height,
                file_size, category, purity, views, favorites_count, upload_date, uploader_id, colors, source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (wid, file_url, thumbnail_url, width, height, file_size, category, purity,
              views, favorites, upload_date, uploader_id, colors, ''))

        # Assign 2-5 tags to each wallpaper
        # Prefer tags that match the category
        tag_count = random.randint(2, 5)
        if category == 'anime':
            preferred_tags = [t for t, (name, cat) in zip(tags, TAGS_DATA) if cat in ('anime', 'fantasy', 'art')]
        elif category == 'people':
            preferred_tags = [t for t, (name, cat) in zip(tags, TAGS_DATA) if cat in ('people', 'general', 'mood')]
        else:
            preferred_tags = [t for t, (name, cat) in zip(tags, TAGS_DATA) if cat in ('nature', 'urban', 'science', 'art', 'mood')]

        if len(preferred_tags) < tag_count:
            preferred_tags = tags[:]

        assigned_tags = random.sample(preferred_tags, min(tag_count, len(preferred_tags)))
        for tag_id in assigned_tags:
            try:
                cursor.execute(
                    "INSERT INTO wallpaper_tags (wallpaper_id, tag_id) VALUES (?, ?)",
                    (wid, tag_id)
                )
            except Exception:
                pass

    # Update tag wallpaper counts
    cursor.execute('''
        UPDATE tags SET wallpaper_count = (
            SELECT COUNT(*) FROM wallpaper_tags WHERE wallpaper_tags.tag_id = tags.id
        )
    ''')

    # Update user upload counts
    cursor.execute('''
        UPDATE users SET uploads_count = (
            SELECT COUNT(*) FROM wallpapers WHERE wallpapers.uploader_id = users.id
        )
    ''')

    # Create favorites
    for user_id in users:
        num_favs = random.randint(3, 20)
        fav_wallpapers = random.sample(wallpaper_ids, min(num_favs, len(wallpaper_ids)))
        for wp_id in fav_wallpapers:
            created_at = random_date_past_year()
            try:
                cursor.execute(
                    "INSERT INTO favorites (user_id, wallpaper_id, created_at) VALUES (?, ?, ?)",
                    (user_id, wp_id, created_at)
                )
            except Exception:
                pass

    # Create collections
    for i, (name, desc) in enumerate(COLLECTION_NAMES):
        user_id = random.choice(users)
        created_at = random_date_past_year()
        is_public = 1 if random.random() > 0.2 else 0
        cursor.execute(
            "INSERT INTO collections (user_id, name, description, is_public, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, name, desc, is_public, created_at)
        )
        coll_id = cursor.lastrowid

        # Add 5-15 wallpapers to each collection
        num_items = random.randint(5, 15)
        coll_wallpapers = random.sample(wallpaper_ids, min(num_items, len(wallpaper_ids)))
        for wp_id in coll_wallpapers:
            added_at = random_date_past_year()
            try:
                cursor.execute(
                    "INSERT INTO collection_items (collection_id, wallpaper_id, added_at) VALUES (?, ?, ?)",
                    (coll_id, wp_id, added_at)
                )
            except Exception:
                pass

    conn.commit()
    conn.close()
    print(f"Seed data created: {len(wallpaper_ids)} wallpapers, {len(TAGS_DATA)} tags, {len(USERNAMES)} users")


if __name__ == '__main__':
    seed_database()
