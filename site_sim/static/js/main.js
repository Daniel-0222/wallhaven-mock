/**
 * Wallhaven Mock - Main JavaScript
 */

document.addEventListener('DOMContentLoaded', function() {

    // ===== Category/Purity Toggle Buttons =====
    function initToggleButtons() {
        const categoryToggles = document.getElementById('category-toggles');
        const purityToggles = document.getElementById('purity-toggles');
        const categoriesInput = document.getElementById('categories-input');
        const purityInput = document.getElementById('purity-input');

        if (categoryToggles && categoriesInput) {
            categoryToggles.querySelectorAll('.toggle-btn').forEach(function(btn) {
                btn.addEventListener('click', function() {
                    btn.classList.toggle('active');
                    updateToggleInput(categoryToggles, categoriesInput);
                });
            });
        }

        if (purityToggles && purityInput) {
            purityToggles.querySelectorAll('.toggle-btn').forEach(function(btn) {
                btn.addEventListener('click', function() {
                    btn.classList.toggle('active');
                    updateToggleInput(purityToggles, purityInput);
                });
            });
        }
    }

    function updateToggleInput(container, input) {
        var active = container.querySelectorAll('.toggle-btn.active');
        var values = [];
        active.forEach(function(btn) {
            values.push(btn.getAttribute('data-value'));
        });
        input.value = values.join(',');
    }

    initToggleButtons();


    // ===== Favorite Button AJAX =====
    function initFavoriteButton() {
        var favBtn = document.getElementById('fav-btn');
        if (!favBtn) return;

        favBtn.addEventListener('click', function(e) {
            e.preventDefault();
            var wallpaperId = favBtn.getAttribute('data-wallpaper-id');

            fetch('/api/favorite', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ wallpaper_id: wallpaperId }),
            })
            .then(function(response) {
                if (response.status === 401) {
                    window.location.href = '/login';
                    return null;
                }
                return response.json();
            })
            .then(function(data) {
                if (!data) return;
                if (data.status === 'added') {
                    favBtn.classList.add('favorited');
                    favBtn.querySelector('span').textContent = 'Favorited';
                    favBtn.querySelector('svg').setAttribute('fill', 'currentColor');
                } else if (data.status === 'removed') {
                    favBtn.classList.remove('favorited');
                    favBtn.querySelector('span').textContent = 'Favorite';
                    favBtn.querySelector('svg').setAttribute('fill', 'none');
                }
            })
            .catch(function(err) {
                console.error('Favorite error:', err);
            });
        });
    }

    initFavoriteButton();


    // ===== Tag Autocomplete / Search Suggestions =====
    function initSearchSuggestions() {
        var heroInput = document.getElementById('hero-search-input');
        var suggestionsBox = document.getElementById('search-suggestions');

        if (!heroInput || !suggestionsBox) return;

        var debounceTimer = null;

        heroInput.addEventListener('input', function() {
            var query = heroInput.value.trim();
            if (query.length < 2) {
                suggestionsBox.style.display = 'none';
                return;
            }

            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(function() {
                fetch('/api/tags/search?q=' + encodeURIComponent(query))
                .then(function(r) { return r.json(); })
                .then(function(tags) {
                    if (tags.length === 0) {
                        suggestionsBox.style.display = 'none';
                        return;
                    }
                    suggestionsBox.innerHTML = '';
                    tags.forEach(function(tag) {
                        var item = document.createElement('div');
                        item.className = 'suggestion-item';
                        item.innerHTML = '<span class="tag-name">' + escapeHtml(tag.name) + '</span><span class="tag-count">' + tag.wallpaper_count + ' wallpapers</span>';
                        item.addEventListener('click', function() {
                            heroInput.value = tag.name;
                            suggestionsBox.style.display = 'none';
                            heroInput.closest('form').submit();
                        });
                        suggestionsBox.appendChild(item);
                    });
                    suggestionsBox.style.display = 'block';
                })
                .catch(function() {
                    suggestionsBox.style.display = 'none';
                });
            }, 250);
        });

        heroInput.addEventListener('blur', function() {
            setTimeout(function() {
                suggestionsBox.style.display = 'none';
            }, 200);
        });

        heroInput.addEventListener('focus', function() {
            if (suggestionsBox.children.length > 0 && heroInput.value.trim().length >= 2) {
                suggestionsBox.style.display = 'block';
            }
        });
    }

    initSearchSuggestions();


    // ===== Upload Tag Autocomplete =====
    function initUploadTagSuggestions() {
        var tagInput = document.getElementById('upload-tags-input');
        var suggestionsBox = document.getElementById('upload-tag-suggestions');

        if (!tagInput || !suggestionsBox) return;

        var debounceTimer = null;

        tagInput.addEventListener('input', function() {
            var parts = tagInput.value.split(',');
            var current = parts[parts.length - 1].trim();
            if (current.length < 1) {
                suggestionsBox.style.display = 'none';
                return;
            }

            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(function() {
                fetch('/api/tags/search?q=' + encodeURIComponent(current))
                .then(function(r) { return r.json(); })
                .then(function(tags) {
                    if (tags.length === 0) {
                        suggestionsBox.style.display = 'none';
                        return;
                    }
                    suggestionsBox.innerHTML = '';
                    tags.forEach(function(tag) {
                        var item = document.createElement('div');
                        item.className = 'suggestion-item';
                        item.innerHTML = '<span class="tag-name">' + escapeHtml(tag.name) + '</span><span class="tag-count">' + tag.wallpaper_count + '</span>';
                        item.addEventListener('click', function() {
                            parts[parts.length - 1] = ' ' + tag.name;
                            tagInput.value = parts.join(',') + ', ';
                            suggestionsBox.style.display = 'none';
                            tagInput.focus();
                        });
                        suggestionsBox.appendChild(item);
                    });
                    suggestionsBox.style.display = 'block';
                })
                .catch(function() {
                    suggestionsBox.style.display = 'none';
                });
            }, 250);
        });

        tagInput.addEventListener('blur', function() {
            setTimeout(function() {
                suggestionsBox.style.display = 'none';
            }, 200);
        });
    }

    initUploadTagSuggestions();


    // ===== Thumbnail Hover Effects =====
    function initThumbnailHover() {
        var cards = document.querySelectorAll('.wallpaper-card');
        cards.forEach(function(card) {
            card.addEventListener('mouseenter', function() {
                card.style.zIndex = '10';
            });
            card.addEventListener('mouseleave', function() {
                card.style.zIndex = '';
            });
        });
    }

    initThumbnailHover();


    // ===== Flash Message Auto-dismiss =====
    function initFlashDismiss() {
        var flashes = document.querySelectorAll('.flash');
        flashes.forEach(function(flash) {
            setTimeout(function() {
                flash.style.opacity = '0';
                flash.style.transition = 'opacity 0.3s ease';
                setTimeout(function() { flash.remove(); }, 300);
            }, 5000);
        });
    }

    initFlashDismiss();


    // ===== Utility =====
    function escapeHtml(text) {
        var div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

});
