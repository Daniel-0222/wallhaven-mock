"""
Main Flask application for wallhaven mock site.
"""

import os
import json
import random
import math
from datetime import datetime
from flask import (
    Flask, render_template, request, redirect, url_for,
    jsonify, session, flash, g
)
from models import get_db, init_db, dict_from_row, rows_to_dicts
from seed_data import seed_database

app = Flask(__name__)
app.secret_key = 'wallhaven-mock-secret-key-2024'

PER_PAGE = 24


# --- Database helpers ---

def query_db(query, args=(), one=False):
    """Query the database and return results as dicts."""
    conn = get_db()
    cursor = conn.execute(query, args)
    rows = cursor.fetchall()
    conn.close()
    if one:
        return dict_from_row(rows[0]) if rows else None
    return rows_to_dicts(rows)


def execute_db(query, args=()):
    """Execute a write query."""
    conn = get_db()
    cursor = conn.execute(query, args)
    conn.commit()
    lastrowid = cursor.lastrowid
    conn.close()
    return lastrowid


# --- Template helpers ---

@app.template_filter('filesizeformat')
def filesizeformat(value):
    """Format file size in bytes to human readable."""
    if value < 1024:
        return f"{value} B"
    elif value < 1024 * 1024:
        return f"{value / 1024:.1f} KB"
    else:
        return f"{value / (1024 * 1024):.1f} MB"


@app.template_filter('timeago')
def timeago_filter(date_str):
    """Convert date string to 'time ago' format."""
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
    except ValueError:
        try:
            dt = datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            return date_str
    now = datetime.now()
    diff = now - dt
    days = diff.days
    if days == 0:
        hours = diff.seconds // 3600
        if hours == 0:
            minutes = diff.seconds // 60
            return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    elif days < 30:
        return f"{days} day{'s' if days != 1 else ''} ago"
    elif days < 365:
        months = days // 30
        return f"{months} month{'s' if months != 1 else ''} ago"
    else:
        years = days // 365
        return f"{years} year{'s' if years != 1 else ''} ago"


@app.template_filter('numberformat')
def numberformat(value):
    """Format large numbers with commas."""
    try:
        return f"{int(value):,}"
    except (ValueError, TypeError):
        return value


@app.context_processor
def inject_globals():
    """Inject global variables into all templates."""
    user = None
    if 'user_id' in session:
        user = query_db("SELECT * FROM users WHERE id = ?", [session['user_id']], one=True)
    return {
        'current_user': user,
        'all_tags': query_db("SELECT * FROM tags ORDER BY wallpaper_count DESC LIMIT 30"),
    }


# --- Helper functions ---

def get_wallpapers_with_tags(wallpapers):
    """Attach tags to a list of wallpaper dicts."""
    if not wallpapers:
        return wallpapers
    conn = get_db()
    for wp in wallpapers:
        tags = conn.execute('''
            SELECT t.* FROM tags t
            JOIN wallpaper_tags wt ON t.id = wt.tag_id
            WHERE wt.wallpaper_id = ?
        ''', [wp['id']]).fetchall()
        wp['tags'] = rows_to_dicts(tags)
        try:
            wp['colors_list'] = json.loads(wp.get('colors', '[]'))
        except (json.JSONDecodeError, TypeError):
            wp['colors_list'] = []
    conn.close()
    return wallpapers


def paginate_query(base_query, args, page, per_page=PER_PAGE):
    """Add pagination to a query. Returns (items, total, pages)."""
    count_query = f"SELECT COUNT(*) as cnt FROM ({base_query})"
    total = query_db(count_query, args, one=True)['cnt']
    total_pages = max(1, math.ceil(total / per_page))
    page = max(1, min(page, total_pages))
    offset = (page - 1) * per_page
    items = query_db(f"{base_query} LIMIT ? OFFSET ?", args + [per_page, offset])
    return items, total, total_pages, page


def build_search_query(params):
    """Build SQL query from search parameters."""
    conditions = []
    args = []

    # Text search - match against tags
    q = params.get('q', '').strip()
    if q:
        conditions.append('''
            w.id IN (
                SELECT wt.wallpaper_id FROM wallpaper_tags wt
                JOIN tags t ON wt.tag_id = t.id
                WHERE t.name LIKE ?
            )
        ''')
        args.append(f'%{q}%')

    # Category filter
    categories = params.get('categories', '')
    if categories:
        cat_list = [c.strip() for c in categories.split(',') if c.strip() in VALID_CATEGORIES]
        if cat_list:
            placeholders = ','.join(['?' for _ in cat_list])
            conditions.append(f"w.category IN ({placeholders})")
            args.extend(cat_list)

    # Purity filter
    purity = params.get('purity', '')
    if purity:
        pur_list = [p.strip() for p in purity.split(',') if p.strip() in VALID_PURITIES]
        if pur_list:
            placeholders = ','.join(['?' for _ in pur_list])
            conditions.append(f"w.purity IN ({placeholders})")
            args.extend(pur_list)

    # Resolution filter
    atleast = params.get('atleast', '')
    if atleast and 'x' in atleast:
        try:
            min_w, min_h = atleast.split('x')
            min_w, min_h = int(min_w), int(min_h)
            conditions.append("w.resolution_width >= ? AND w.resolution_height >= ?")
            args.extend([min_w, min_h])
        except ValueError:
            pass

    # Ratio filter
    ratios = params.get('ratios', '')
    if ratios and 'x' in ratios:
        try:
            rw, rh = ratios.split('x')
            rw, rh = int(rw), int(rh)
            ratio = rw / rh
            conditions.append("CAST(w.resolution_width AS FLOAT) / w.resolution_height BETWEEN ? AND ?")
            args.extend([ratio - 0.05, ratio + 0.05])
        except (ValueError, ZeroDivisionError):
            pass

    where_clause = " AND ".join(conditions) if conditions else "1=1"

    # Sorting
    sorting = params.get('sorting', 'date_added')
    order = params.get('order', 'desc').upper()
    if order not in ('ASC', 'DESC'):
        order = 'DESC'

    sort_map = {
        'date_added': 'w.upload_date',
        'relevance': 'w.views',
        'random': 'RANDOM()',
        'views': 'w.views',
        'favorites': 'w.favorites_count',
        'toplist': 'w.favorites_count',
    }
    sort_col = sort_map.get(sorting, 'w.upload_date')
    if sorting == 'random':
        order_clause = 'ORDER BY RANDOM()'
    else:
        order_clause = f'ORDER BY {sort_col} {order}'

    base_query = f"SELECT w.* FROM wallpapers w WHERE {where_clause} {order_clause}"
    return base_query, args


VALID_CATEGORIES = {'general', 'anime', 'people'}
VALID_PURITIES = {'sfw', 'sketchy'}


# --- Routes ---

@app.route('/')
def index():
    """Homepage with hero search and latest wallpapers."""
    latest = query_db("SELECT * FROM wallpapers ORDER BY upload_date DESC LIMIT 24")
    latest = get_wallpapers_with_tags(latest)
    popular_tags = query_db("SELECT * FROM tags ORDER BY wallpaper_count DESC LIMIT 20")
    return render_template('index.html', wallpapers=latest, popular_tags=popular_tags)


@app.route('/search')
def search():
    """Search results with filters."""
    page = request.args.get('page', 1, type=int)
    base_query, args = build_search_query(request.args)
    wallpapers, total, total_pages, page = paginate_query(base_query, args, page)
    wallpapers = get_wallpapers_with_tags(wallpapers)

    return render_template('search.html',
                           wallpapers=wallpapers,
                           total=total,
                           page=page,
                           total_pages=total_pages,
                           query=request.args.get('q', ''),
                           params=request.args)


@app.route('/w/<wallpaper_id>')
def wallpaper_detail(wallpaper_id):
    """Wallpaper detail page."""
    wp = query_db("SELECT * FROM wallpapers WHERE id = ?", [wallpaper_id], one=True)
    if not wp:
        return render_template('index.html', wallpapers=[], popular_tags=[]), 404

    # Get tags
    tags = query_db('''
        SELECT t.* FROM tags t
        JOIN wallpaper_tags wt ON t.id = wt.tag_id
        WHERE wt.wallpaper_id = ?
    ''', [wallpaper_id])

    # Get uploader
    uploader = query_db("SELECT * FROM users WHERE id = ?", [wp['uploader_id']], one=True)

    # Parse colors
    try:
        colors = json.loads(wp.get('colors', '[]'))
    except (json.JSONDecodeError, TypeError):
        colors = []

    # Increment views
    execute_db("UPDATE wallpapers SET views = views + 1 WHERE id = ?", [wallpaper_id])

    # Check if favorited
    is_favorited = False
    if 'user_id' in session:
        fav = query_db("SELECT 1 FROM favorites WHERE user_id = ? AND wallpaper_id = ?",
                        [session['user_id'], wallpaper_id], one=True)
        is_favorited = fav is not None

    # Related wallpapers (same tags)
    tag_ids = [t['id'] for t in tags]
    related = []
    if tag_ids:
        placeholders = ','.join(['?' for _ in tag_ids])
        related = query_db(f'''
            SELECT DISTINCT w.* FROM wallpapers w
            JOIN wallpaper_tags wt ON w.id = wt.wallpaper_id
            WHERE wt.tag_id IN ({placeholders}) AND w.id != ?
            ORDER BY w.favorites_count DESC
            LIMIT 6
        ''', tag_ids + [wallpaper_id])
        related = get_wallpapers_with_tags(related)

    return render_template('wallpaper.html',
                           wallpaper=wp,
                           tags=tags,
                           uploader=uploader,
                           colors=colors,
                           is_favorited=is_favorited,
                           related=related)


@app.route('/latest')
def latest():
    """Latest wallpapers page."""
    page = request.args.get('page', 1, type=int)
    base_query = "SELECT * FROM wallpapers ORDER BY upload_date DESC"
    wallpapers, total, total_pages, page = paginate_query(base_query, [], page)
    wallpapers = get_wallpapers_with_tags(wallpapers)
    return render_template('latest.html',
                           wallpapers=wallpapers, total=total,
                           page=page, total_pages=total_pages)


@app.route('/hot')
def hot():
    """Hot/trending wallpapers."""
    page = request.args.get('page', 1, type=int)
    # "Hot" = recent + high views
    base_query = """
        SELECT * FROM wallpapers
        WHERE upload_date >= date('now', '-30 days')
        ORDER BY views DESC
    """
    wallpapers, total, total_pages, page = paginate_query(base_query, [], page)
    wallpapers = get_wallpapers_with_tags(wallpapers)
    return render_template('hot.html',
                           wallpapers=wallpapers, total=total,
                           page=page, total_pages=total_pages)


@app.route('/toplist')
def toplist():
    """Top wallpapers with time range."""
    page = request.args.get('page', 1, type=int)
    timerange = request.args.get('timerange', '1M')

    range_map = {
        '1d': '-1 days',
        '3d': '-3 days',
        '1w': '-7 days',
        '1M': '-30 days',
        '3M': '-90 days',
        '6M': '-180 days',
        '1y': '-365 days',
    }
    date_filter = range_map.get(timerange, '-30 days')

    base_query = f"""
        SELECT * FROM wallpapers
        WHERE upload_date >= date('now', '{date_filter}')
        ORDER BY favorites_count DESC
    """
    wallpapers, total, total_pages, page = paginate_query(base_query, [], page)
    wallpapers = get_wallpapers_with_tags(wallpapers)
    return render_template('toplist.html',
                           wallpapers=wallpapers, total=total,
                           page=page, total_pages=total_pages,
                           timerange=timerange)


@app.route('/random')
def random_wallpapers():
    """Random wallpapers."""
    wallpapers = query_db("SELECT * FROM wallpapers ORDER BY RANDOM() LIMIT 24")
    wallpapers = get_wallpapers_with_tags(wallpapers)
    return render_template('random.html', wallpapers=wallpapers)


@app.route('/tag/<int:tag_id>')
def tag_view(tag_id):
    """Wallpapers by tag."""
    tag = query_db("SELECT * FROM tags WHERE id = ?", [tag_id], one=True)
    if not tag:
        return redirect(url_for('index'))

    page = request.args.get('page', 1, type=int)
    base_query = """
        SELECT w.* FROM wallpapers w
        JOIN wallpaper_tags wt ON w.id = wt.wallpaper_id
        WHERE wt.tag_id = ?
        ORDER BY w.upload_date DESC
    """
    wallpapers, total, total_pages, page = paginate_query(base_query, [tag_id], page)
    wallpapers = get_wallpapers_with_tags(wallpapers)
    return render_template('tag.html',
                           tag=tag, wallpapers=wallpapers,
                           total=total, page=page, total_pages=total_pages)


@app.route('/user/<username>')
def user_profile(username):
    """User profile page."""
    user = query_db("SELECT * FROM users WHERE username = ?", [username], one=True)
    if not user:
        return redirect(url_for('index'))

    tab = request.args.get('tab', 'uploads')

    uploads = query_db("SELECT * FROM wallpapers WHERE uploader_id = ? ORDER BY upload_date DESC LIMIT 24",
                       [user['id']])
    uploads = get_wallpapers_with_tags(uploads)

    favorites_rows = query_db('''
        SELECT w.* FROM wallpapers w
        JOIN favorites f ON w.id = f.wallpaper_id
        WHERE f.user_id = ?
        ORDER BY f.created_at DESC LIMIT 24
    ''', [user['id']])
    favorites_rows = get_wallpapers_with_tags(favorites_rows)

    collections = query_db("SELECT * FROM collections WHERE user_id = ? ORDER BY created_at DESC",
                           [user['id']])

    return render_template('user.html',
                           profile_user=user,
                           uploads=uploads,
                           favorites=favorites_rows,
                           collections=collections,
                           active_tab=tab)


@app.route('/upload', methods=['GET', 'POST'])
def upload():
    """Upload wallpaper form."""
    if request.method == 'POST':
        if 'user_id' not in session:
            flash('You must be logged in to upload.', 'error')
            return redirect(url_for('login'))

        # Generate a new wallpaper ID
        chars = '0123456789abcdefghijklmnopqrstuvwxyz'
        wid = ''.join(random.choice(chars) for _ in range(6))

        title = request.form.get('title', 'Untitled')
        category = request.form.get('category', 'general')
        purity = request.form.get('purity', 'sfw')
        tags_str = request.form.get('tags', '')
        res_w = request.form.get('resolution_width', 1920, type=int)
        res_h = request.form.get('resolution_height', 1080, type=int)

        seed_val = f"upload{wid}"
        file_url = f"https://picsum.photos/seed/{seed_val}/{res_w}/{res_h}"
        thumbnail_url = f"https://picsum.photos/seed/{seed_val}/300/200"

        execute_db('''
            INSERT INTO wallpapers (id, file_url, thumbnail_url, resolution_width, resolution_height,
                file_size, category, purity, views, favorites_count, upload_date, uploader_id, colors)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?, '[]')
        ''', [wid, file_url, thumbnail_url, res_w, res_h, random.randint(500000, 10000000),
              category, purity, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), session['user_id']])

        # Handle tags
        if tags_str:
            for tag_name in tags_str.split(','):
                tag_name = tag_name.strip().lower()
                if not tag_name:
                    continue
                existing = query_db("SELECT id FROM tags WHERE name = ?", [tag_name], one=True)
                if existing:
                    tag_id = existing['id']
                else:
                    tag_id = execute_db("INSERT INTO tags (name, category, wallpaper_count) VALUES (?, 'general', 0)",
                                        [tag_name])
                execute_db("INSERT OR IGNORE INTO wallpaper_tags (wallpaper_id, tag_id) VALUES (?, ?)",
                           [wid, tag_id])

            # Update tag counts
            conn = get_db()
            conn.execute('''
                UPDATE tags SET wallpaper_count = (
                    SELECT COUNT(*) FROM wallpaper_tags WHERE wallpaper_tags.tag_id = tags.id
                )
            ''')
            conn.commit()
            conn.close()

        # Update user upload count
        execute_db("UPDATE users SET uploads_count = uploads_count + 1 WHERE id = ?", [session['user_id']])

        flash('Wallpaper uploaded successfully!', 'success')
        return redirect(url_for('wallpaper_detail', wallpaper_id=wid))

    all_tags = query_db("SELECT * FROM tags ORDER BY name")
    return render_template('upload.html', all_tags=all_tags)


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        user = query_db("SELECT * FROM users WHERE username = ?", [username], one=True)
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f'Welcome back, {user["username"]}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('User not found. Try one of the registered usernames.', 'error')
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Register page."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        if not username:
            flash('Username is required.', 'error')
            return render_template('register.html')

        existing = query_db("SELECT id FROM users WHERE username = ?", [username], one=True)
        if existing:
            flash('Username already taken.', 'error')
            return render_template('register.html')

        user_id = execute_db(
            "INSERT INTO users (username, password_hash, avatar_url, join_date, uploads_count) VALUES (?, ?, ?, ?, 0)",
            [username, 'pbkdf2:sha256:mock',
             f"https://picsum.photos/seed/{username}/150/150",
             datetime.now().strftime('%Y-%m-%d')]
        )
        session['user_id'] = user_id
        session['username'] = username
        flash(f'Welcome to Wallhaven, {username}!', 'success')
        return redirect(url_for('index'))

    return render_template('register.html')


@app.route('/logout')
def logout():
    """Logout."""
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('index'))


@app.route('/collections/<int:collection_id>')
def collection_view(collection_id):
    """View a collection."""
    coll = query_db("SELECT * FROM collections WHERE id = ?", [collection_id], one=True)
    if not coll:
        return redirect(url_for('index'))

    owner = query_db("SELECT * FROM users WHERE id = ?", [coll['user_id']], one=True)

    page = request.args.get('page', 1, type=int)
    base_query = """
        SELECT w.* FROM wallpapers w
        JOIN collection_items ci ON w.id = ci.wallpaper_id
        WHERE ci.collection_id = ?
        ORDER BY ci.added_at DESC
    """
    wallpapers, total, total_pages, page = paginate_query(base_query, [collection_id], page)
    wallpapers = get_wallpapers_with_tags(wallpapers)

    return render_template('collection.html',
                           collection=coll, owner=owner,
                           wallpapers=wallpapers, total=total,
                           page=page, total_pages=total_pages)


# --- API Routes ---

@app.route('/api/favorite', methods=['POST'])
def api_favorite():
    """Toggle favorite on a wallpaper."""
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401

    data = request.get_json() or {}
    wallpaper_id = data.get('wallpaper_id', '')

    existing = query_db("SELECT 1 FROM favorites WHERE user_id = ? AND wallpaper_id = ?",
                        [session['user_id'], wallpaper_id], one=True)

    if existing:
        execute_db("DELETE FROM favorites WHERE user_id = ? AND wallpaper_id = ?",
                   [session['user_id'], wallpaper_id])
        execute_db("UPDATE wallpapers SET favorites_count = MAX(0, favorites_count - 1) WHERE id = ?",
                   [wallpaper_id])
        return jsonify({'status': 'removed', 'wallpaper_id': wallpaper_id})
    else:
        execute_db("INSERT INTO favorites (user_id, wallpaper_id, created_at) VALUES (?, ?, ?)",
                   [session['user_id'], wallpaper_id, datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
        execute_db("UPDATE wallpapers SET favorites_count = favorites_count + 1 WHERE id = ?",
                   [wallpaper_id])
        return jsonify({'status': 'added', 'wallpaper_id': wallpaper_id})


@app.route('/api/collection/add', methods=['POST'])
def api_collection_add():
    """Add wallpaper to a collection."""
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401

    data = request.get_json() or {}
    collection_id = data.get('collection_id')
    wallpaper_id = data.get('wallpaper_id', '')

    coll = query_db("SELECT * FROM collections WHERE id = ? AND user_id = ?",
                    [collection_id, session['user_id']], one=True)
    if not coll:
        return jsonify({'error': 'Collection not found'}), 404

    try:
        execute_db("INSERT INTO collection_items (collection_id, wallpaper_id, added_at) VALUES (?, ?, ?)",
                   [collection_id, wallpaper_id, datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
        return jsonify({'status': 'added', 'collection_id': collection_id, 'wallpaper_id': wallpaper_id})
    except Exception:
        return jsonify({'status': 'already_exists'})


@app.route('/api/tags/search')
def api_tags_search():
    """Search tags for autocomplete."""
    q = request.args.get('q', '').strip()
    if len(q) < 1:
        return jsonify([])
    tags = query_db("SELECT * FROM tags WHERE name LIKE ? ORDER BY wallpaper_count DESC LIMIT 10",
                    [f'%{q}%'])
    return jsonify(tags)


# --- Env Support Routes ---

@app.route('/env/reset')
def env_reset():
    """Reset database to seed state."""
    seed_database()
    session.clear()
    return jsonify({'status': 'ok', 'message': 'Database reset to seed state'})


@app.route('/env/state')
def env_state():
    """JSON dump of current database state."""
    state = {
        'wallpapers_count': query_db("SELECT COUNT(*) as cnt FROM wallpapers", one=True)['cnt'],
        'tags_count': query_db("SELECT COUNT(*) as cnt FROM tags", one=True)['cnt'],
        'users_count': query_db("SELECT COUNT(*) as cnt FROM users", one=True)['cnt'],
        'favorites_count': query_db("SELECT COUNT(*) as cnt FROM favorites", one=True)['cnt'],
        'collections_count': query_db("SELECT COUNT(*) as cnt FROM collections", one=True)['cnt'],
        'users': query_db("SELECT id, username, uploads_count FROM users"),
        'top_tags': query_db("SELECT * FROM tags ORDER BY wallpaper_count DESC LIMIT 20"),
    }
    return jsonify(state)


@app.route('/env/user/<int:user_id>/favorites')
def env_user_favorites(user_id):
    """User's favorites."""
    favs = query_db('''
        SELECT w.*, f.created_at as favorited_at FROM wallpapers w
        JOIN favorites f ON w.id = f.wallpaper_id
        WHERE f.user_id = ?
        ORDER BY f.created_at DESC
    ''', [user_id])
    return jsonify({'user_id': user_id, 'favorites': favs})


@app.route('/env/user/<int:user_id>/collections')
def env_user_collections(user_id):
    """User's collections with items."""
    collections = query_db("SELECT * FROM collections WHERE user_id = ?", [user_id])
    result = []
    for coll in collections:
        items = query_db('''
            SELECT w.id, w.thumbnail_url, w.category FROM wallpapers w
            JOIN collection_items ci ON w.id = ci.wallpaper_id
            WHERE ci.collection_id = ?
        ''', [coll['id']])
        coll['items'] = items
        result.append(coll)
    return jsonify({'user_id': user_id, 'collections': result})


@app.route('/env/wallpaper/<wallpaper_id>/info')
def env_wallpaper_info(wallpaper_id):
    """Wallpaper metadata."""
    wp = query_db("SELECT * FROM wallpapers WHERE id = ?", [wallpaper_id], one=True)
    if not wp:
        return jsonify({'error': 'Not found'}), 404
    tags = query_db('''
        SELECT t.* FROM tags t
        JOIN wallpaper_tags wt ON t.id = wt.tag_id
        WHERE wt.wallpaper_id = ?
    ''', [wallpaper_id])
    wp['tags'] = tags
    uploader = query_db("SELECT id, username FROM users WHERE id = ?", [wp['uploader_id']], one=True)
    wp['uploader'] = uploader
    return jsonify(wp)


# --- Startup ---

def ensure_db():
    """Ensure database is initialized and seeded."""
    init_db()
    try:
        count = query_db("SELECT COUNT(*) as cnt FROM wallpapers", one=True)
        if count['cnt'] == 0:
            print("No data found, seeding database...")
            seed_database()
    except Exception:
        seed_database()


# Always ensure DB is ready when module is loaded
ensure_db()


if __name__ == '__main__':
    print("Starting wallhaven mock on http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
