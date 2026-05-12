# Wallhaven.cc - Target Site Specification

## Overview
Wallhaven.cc is a wallpaper discovery and sharing platform. Users can browse, search, upload, and collect high-resolution wallpapers. The site has a clean, dark-themed UI with a focus on visual content.

## Core Pages

### 1. Homepage (`/`)
- Large hero search bar at center
- Navigation bar with: Logo, Latest, Hot, Toplist, Random, Upload, login/register
- Featured/latest wallpapers grid below
- Footer with links

### 2. Search / Browse (`/search`)
- Grid of wallpaper thumbnails (3-4 per row)
- Search bar at top
- Filter sidebar/toolbar:
  - Categories: General, Anime, People (toggle buttons)
  - Purity: SFW, Sketchy, NSFW (toggle buttons)
  - Sorting: Date Added, Relevance, Random, Views, Favorites, Toplist
  - Order: Descending / Ascending
  - Resolution filters (e.g., 1920x1080, at least / exactly)
  - Aspect ratio filters (16x9, 16x10, etc.)
  - Color picker filter
- Pagination at bottom
- Each thumbnail shows: resolution badge, category icon

### 3. Wallpaper Detail (`/w/<id>`)
- Full wallpaper preview (large)
- Sidebar info:
  - Resolution
  - File size
  - Category & Purity
  - Views count
  - Favorites count
  - Upload date
  - Uploader info (avatar + username)
  - Tags list (clickable)
  - Colors palette
- Actions: Download, Add to Favorites, Add to Collection
- Similar wallpapers section

### 4. Latest (`/latest`)
- Grid of most recently uploaded wallpapers
- Pagination

### 5. Hot (`/hot`)
- Grid of trending/popular wallpapers
- Pagination

### 6. Toplist (`/toplist`)
- Grid of top-rated wallpapers
- Time range filter: 1 day, 3 days, 1 week, 1 month, 3 months, 6 months, 1 year
- Pagination

### 7. Random (`/random`)
- Random wallpapers grid
- Refresh for new set

### 8. Tag Page (`/tag/<id>`)
- Shows all wallpapers with a specific tag
- Tag info header

### 9. User Profile (`/user/<username>`)
- User avatar and info
- Uploaded wallpapers tab
- Collections tab
- Favorites tab

### 10. Upload Page (`/upload`)
- Drag & drop or file picker
- Title, tags, category, purity fields

### 11. Login / Register
- Standard auth forms

### 12. Settings (`/settings`)
- Account settings
- Display preferences (thumbnails per page, NSFW toggle)

## Visual Design
- Dark theme (#1b2838 background)
- Green accent color (#00e886)
- Card-based wallpaper grid
- Hover effects on thumbnails showing info overlay
- Clean sans-serif typography
- Responsive layout

## Key Interactions
- Search with autocomplete for tags
- Category/Purity toggle buttons (can multi-select)
- Wallpaper favoriting (heart icon)
- Tag clicking navigates to tag search
- Color-based search
- Resolution/ratio filtering
- Infinite scroll or pagination
