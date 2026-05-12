# Feature Inventory - Wallhaven.cc Mock

## Required Features (Must Have)

### Navigation & Layout
- [x] Top navigation bar with logo, links (Latest, Hot, Toplist, Random)
- [x] Search bar in navigation
- [x] Dark theme matching wallhaven aesthetic
- [x] Responsive grid layout for wallpaper thumbnails
- [x] Footer

### Homepage
- [x] Hero section with centered search
- [x] Latest wallpapers grid preview
- [x] Quick category navigation

### Search & Browse
- [x] Text-based search with results
- [x] Category filters (General, Anime, People)
- [x] Purity filters (SFW, Sketchy)
- [x] Sort options (Date Added, Views, Favorites, Relevance)
- [x] Order toggle (Asc/Desc)
- [x] Resolution filter
- [x] Pagination
- [x] Result count display

### Wallpaper Detail Page
- [x] Large wallpaper preview image
- [x] Metadata sidebar (resolution, file size, views, favorites, date)
- [x] Uploader info
- [x] Tags list (clickable)
- [x] Color palette display
- [x] Download button
- [x] Favorite button
- [x] Similar wallpapers section

### Latest Page
- [x] Chronologically sorted wallpaper grid
- [x] Pagination

### Hot Page
- [x] Trending wallpapers (sorted by recent views/favorites)
- [x] Pagination

### Toplist Page
- [x] Top wallpapers by favorites
- [x] Time range filter (1d, 3d, 1w, 1m, 3m, 6m, 1y)
- [x] Pagination

### Random Page
- [x] Random wallpaper selection
- [x] Refresh button

### Tag System
- [x] Tag pages showing wallpapers by tag
- [x] Tag search/autocomplete
- [x] Popular tags display

### User System
- [x] Login / Register forms
- [x] User profile page
- [x] User's uploads tab
- [x] User's favorites tab
- [x] User's collections

### Upload
- [x] Upload form with file picker
- [x] Title, tags, category, purity fields
- [x] Upload confirmation

### Collections
- [x] Create collection
- [x] Add wallpaper to collection
- [x] View collection page

## Nice-to-Have Features
- [ ] Color-based search
- [ ] Aspect ratio filter
- [ ] Wallpaper comments
- [ ] User settings page
- [ ] NSFW toggle (behind login)
- [ ] Drag & drop upload

## Hidden Env-Support Routes
- `/env/reset` - Reset all state to seed data
- `/env/state` - Get current state snapshot
- `/env/user/<id>/favorites` - Get user favorites
- `/env/user/<id>/collections` - Get user collections
- `/env/wallpaper/<id>/info` - Get wallpaper metadata
