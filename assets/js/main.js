/* === Minglu Lighting — Main JS === */
/* global PRODUCTS, CATEGORIES */

const WHATSAPP_NUMBER = '8618098910947';
const WHATSAPP_ICON = '<svg viewBox="0 0 24 24" fill="currentColor" width="16" height="16"><path d="M17.47 14.64c-.27-.13-1.62-.8-1.87-.89-.25-.09-.43-.13-.62.13-.19.27-.75.89-.92 1.07-.17.18-.34.2-.62.07-.27-.13-1.15-.42-2.19-1.35-.81-.73-1.36-1.63-1.52-1.9-.17-.27 0-.42.13-.55.13-.13.27-.34.41-.52.13-.17.17-.27.27-.47.09-.2.04-.37 0-.5-.04-.13-.62-1.5-.85-2.06-.22-.54-.45-.47-.62-.48h-.52c-.17 0-.47.07-.7.37-.24.3-.92.9-.92 2.2s.94 2.56 1.07 2.73c.13.17 1.88 2.87 4.57 3.88.64.27 1.13.43 1.52.55.64.2 1.22.17 1.68.1.52-.08 1.62-.66 1.85-1.3.23-.63.23-1.17.16-1.3-.07-.13-.25-.2-.52-.33zM12.02 21.47c-1.14 0-2.27-.17-3.34-.5l-.24-.09-2.49.65.67-2.43-.16-.25A9.18 9.18 0 012.7 12.02C2.7 6.98 6.83 3 12.02 3c2.42 0 4.7.94 6.4 2.64a8.98 8.98 0 012.6 6.38c0 5.2-4.13 9.45-9 9.45z"/></svg>';

/* ===== Product Gallery State ===== */
let currentGalleryIndex = 0;
let galleryImages = [];

/* ===== Header scroll effect ===== */
function initHeaderScroll() {
    const header = document.getElementById('header');
    if (!header) return;
    window.addEventListener('scroll', () => {
        header.classList.toggle('scrolled', window.scrollY > 30);
    });
}

/* ===== Hero Carousel ===== */
let heroSlideIndex = 0;
let heroSlideTimer = null;

function initHeroCarousel() {
    const slides = document.querySelectorAll('#heroCarousel .hero-product-img');
    const dots = document.querySelectorAll('#heroCarouselDots .dot');
    if (!slides.length) return;
    heroSlideTimer = setInterval(() => {
        heroSlideIndex = (heroSlideIndex + 1) % slides.length;
        updateHeroSlide(slides, dots);
    }, 4000);
}

function setHeroSlide(n) {
    const slides = document.querySelectorAll('#heroCarousel .hero-product-img');
    const dots = document.querySelectorAll('#heroCarouselDots .dot');
    heroSlideIndex = n;
    updateHeroSlide(slides, dots);
    clearInterval(heroSlideTimer);
    heroSlideTimer = setInterval(() => {
        heroSlideIndex = (heroSlideIndex + 1) % slides.length;
        updateHeroSlide(slides, dots);
    }, 4000);
}

function updateHeroSlide(slides, dots) {
    slides.forEach((s, i) => s.classList.toggle('active', i === heroSlideIndex));
    dots.forEach((d, i) => d.classList.toggle('active', i === heroSlideIndex));
}

function heroSlidePrev() {
    const slides = document.querySelectorAll('#heroCarousel .hero-product-img');
    const dots = document.querySelectorAll('#heroCarouselDots .dot');
    heroSlideIndex = (heroSlideIndex - 1 + slides.length) % slides.length;
    updateHeroSlide(slides, dots);
    clearInterval(heroSlideTimer);
    heroSlideTimer = setInterval(() => {
        heroSlideIndex = (heroSlideIndex + 1) % slides.length;
        updateHeroSlide(slides, dots);
    }, 4000);
}

function heroSlideNext() {
    const slides = document.querySelectorAll('#heroCarousel .hero-product-img');
    const dots = document.querySelectorAll('#heroCarouselDots .dot');
    heroSlideIndex = (heroSlideIndex + 1) % slides.length;
    updateHeroSlide(slides, dots);
    clearInterval(heroSlideTimer);
    heroSlideTimer = setInterval(() => {
        heroSlideIndex = (heroSlideIndex + 1) % slides.length;
        updateHeroSlide(slides, dots);
    }, 4000);
}

/* ===== Mobile menu ===== */
function initMobileMenu() {
    const btn = document.getElementById('mobileMenuBtn');
    const nav = document.getElementById('mainNav');
    if (!btn || !nav) return;
    btn.addEventListener('click', () => {
        nav.classList.toggle('open');
        btn.classList.toggle('active');
    });
}

/* ===== Build category dropdown ===== */
function buildCategoryDropdown() {
    const dd = document.getElementById('productsDropdown');
    if (!dd || typeof CATEGORIES === 'undefined') return;
    const base = (window.location.pathname.includes('/product/') || window.location.pathname.includes('/blog/') || window.location.pathname.includes('/category/')) ? '../' : '';
    dd.innerHTML = CATEGORIES.map(c =>
        `<a href="${base}category/${c.slug}.html">${c.name}</a>`
    ).join('');
}

/* ===== Build category cards (homepage) ===== */
function buildCategoryCards() {
    const grid = document.getElementById('categoriesGrid');
    if (!grid || typeof CATEGORIES === 'undefined' || typeof PRODUCTS === 'undefined') return;

    // Find a representative product image for each category, avoiding featured-product images
    function normImg(s) {
        try { return decodeURIComponent(s).replace(/^\.\//, ''); } catch (e) { return s; }
    }
    const featuredImages = new Set(
        PRODUCTS.filter(p => p.featured && p.image).map(p => normImg(p.image))
    );
    function getCategoryImage(slug) {
        const list = PRODUCTS.filter(p => p.categorySlug === slug && p.image && !p.image.includes('placeholder'));
        const product = list.find(p => !featuredImages.has(normImg(p.image))) || list[0];
        if (product) return product.image;
        const anyProduct = PRODUCTS.find(p => p.categorySlug === slug);
        return anyProduct ? anyProduct.image : '';
    }

    grid.innerHTML = CATEGORIES.map(c => {
        const img = getCategoryImage(c.slug);
        return `
        <a href="category/${c.slug}.html" class="category-card">
            <div class="category-img">
                ${img ? `<img src="${img}" alt="${c.name}" loading="lazy" onerror="this.parentElement.innerHTML='<div class=\\'category-icon\\'>💡</div>'">` : `<div class="category-icon">💡</div>`}
            </div>
            <div class="category-title-bar">
                <h3>${c.name}</h3>
            </div>
        </a>`;
    }).join('');
}

/* ===== Build product card HTML ===== */
function buildProductCard(p) {
    return `
        <div class="product-card fade-in-up">
            <a href="product/${p.id}.html" class="product-card-img" target="_blank">
                <img src="${p.image || 'assets/images/placeholder.svg'}" alt="${p.name}" loading="lazy"
                     onerror="this.onerror=null;this.src='assets/images/placeholder.svg'">
                <div class="product-card-badge">${p.category}</div>
                ${p.description ? `<div class="product-card-overlay"><p>${p.description}</p></div>` : ''}
            </a>
            <div class="product-card-body">
                <h3><a href="product/${p.id}.html" class="product-card-title" target="_blank">${p.shortName || p.name}</a></h3>
                <div class="product-card-actions">
                    <a href="https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent('Hi Minglu Lighting, I have a project and need a quote for: ' + p.name)}" class="btn-whatsapp" target="_blank">
                        ${WHATSAPP_ICON}
                        WhatsApp
                    </a>
                </div>
            </div>
        </div>`;
}

/* ===== Render featured products on homepage ===== */
function renderFeaturedProducts() {
    const grid = document.getElementById('featuredProducts');
    if (!grid || typeof PRODUCTS === 'undefined') return;
    const featured = PRODUCTS.filter(p => p.featured).slice(0, 9);
    grid.innerHTML = featured.map(p => buildProductCard(p)).join('');
}

/* ===== Product listing page ===== */
function initProductsPage() {
    const grid = document.getElementById('productsGrid');
    const filterBar = document.getElementById('filterBar');
    if (!grid) return;

    // Build filter buttons as real links to the static category pages.
    // Category URLs live at /category/<slug>.html only; products.html is the "All Products" hub.
    if (filterBar && typeof CATEGORIES !== 'undefined') {
        let buttons = '<button class="filter-btn active" data-category="all" type="button">All Products</button>';
        buttons += CATEGORIES.map(c =>
            `<a class="filter-btn" href="category/${c.slug}.html">${c.name}</a>`
        ).join('');
        filterBar.innerHTML = buttons;

        filterBar.addEventListener('click', (e) => {
            if (e.target.dataset.category !== 'all') return;
            history.replaceState(null, '', 'products.html');
            renderProductsGrid('all');
        });
    }

    // Search query only; category URLs are unified on /category/<slug>.html.
    const params = new URLSearchParams(window.location.search);
    const qParam = (params.get('q') || '').trim().toLowerCase();
    if (qParam) {
        renderProductList(PRODUCTS.filter(p =>
            [p.name, p.shortName, p.category, p.description].some(v => (v || '').toLowerCase().includes(qParam))
        ), 'No products match your search.');
    } else {
        renderProductsGrid('all');
    }
}

function renderProductList(list, emptyText) {
    const grid = document.getElementById('productsGrid');
    if (!grid) return;
    grid.innerHTML = list.length
        ? list.map(p => buildProductCard(p)).join('')
        : '<p style="grid-column:1/-1;text-align:center;color:var(--gray-500);padding:60px 0;">' + (emptyText || 'No products found.') + '</p>';
}

function renderProductsGrid(filter) {
    if (typeof PRODUCTS === 'undefined') return;
    const filtered = filter === 'all' ? PRODUCTS : PRODUCTS.filter(p => p.categorySlug === filter);
    renderProductList(filtered, 'No products found in this category.');
}

/* ===== Product detail page ===== */
function initProductDetailPage() {
    const container = document.getElementById('productDetail');
    if (!container || typeof PRODUCTS === 'undefined') return;

    const params = new URLSearchParams(window.location.search);
    const id = params.get('id');

    // Static page mode: no ?id= param, content is pre-rendered
    // Just initialize galleryImages from DOM so carousel JS still works
    if (!id) {
        const mainImg = document.getElementById('productMainImg');
        if (mainImg && mainImg.src) {
            let path = mainImg.src.replace(window.location.origin + '/', '');
            if (!path.startsWith('..')) path = '../' + path;
            galleryImages = [path];
        }
        document.querySelectorAll('.gallery-thumb img').forEach(img => {
            let src = img.src.replace(window.location.origin + '/', '');
            if (src.startsWith('../')) src = '../' + src.replace(/^\.\.\//, '');
            if (!src.startsWith('..')) src = '../' + src;
            if (src && !galleryImages.includes(src)) galleryImages.push(src);
        });
        initGallerySwipe();
        return;
    }

    const p = PRODUCTS.find(x => x.id === id);
    if (!p) { container.innerHTML = '<p>Product not found.</p>'; return; }

    // Breadcrumb
    const breadcrumb = document.getElementById('breadcrumbProduct');
    if (breadcrumb) breadcrumb.textContent = p.name;

    // Build gallery images (main image + gallery images)
    galleryImages = [];
    if (p.image) galleryImages.push(p.image);
    if (p.galleryImages && p.galleryImages.length > 0) {
        p.galleryImages.forEach(img => {
            if (img) galleryImages.push(img);
        });
    }
    currentGalleryIndex = 0;

    // Main image
    const mainImg = document.getElementById('productMainImg');
    if (mainImg && galleryImages.length > 0) {
        mainImg.src = galleryImages[0];
        mainImg.alt = p.name;
        mainImg.onerror = () => { mainImg.src = 'assets/images/placeholder.svg'; };
    } else if (mainImg) {
        mainImg.src = p.image || 'assets/images/placeholder.svg';
        mainImg.alt = p.name;
        mainImg.onerror = () => { mainImg.src = 'assets/images/placeholder.svg'; };
    }

    // Thumbnails
    const thumbsContainer = document.getElementById('galleryThumbs');
    if (thumbsContainer && galleryImages.length > 1) {
        thumbsContainer.innerHTML = galleryImages.map((img, idx) => `
            <div class="gallery-thumb${idx === 0 ? ' active' : ''}" onclick="switchGalleryImage(${idx}, this)">
                <img src="${img}" alt="${p.name}" loading="lazy" onerror="this.parentElement.style.display='none'">
            </div>
        `).join('');
        thumbsContainer.style.display = 'flex';
    } else if (thumbsContainer) {
        thumbsContainer.style.display = 'none';
    }

    // Touch swipe support for mobile gallery
    initGallerySwipe();

    // Detail images section
    const detailSection = document.getElementById('detailImagesSection');
    const detailGrid = document.getElementById('detailImagesGrid');
    if (detailSection && detailGrid && p.detailImages && p.detailImages.length > 0) {
        // Filter out duplicate detail images
        const uniqueDetails = [...new Set(p.detailImages)];
        detailGrid.innerHTML = uniqueDetails.map(img =>
            `<img src="${img}" alt="${p.name} detail" loading="lazy" onerror="this.parentElement.removeChild(this)">`
        ).join('');
        detailSection.style.display = 'block';
    }

    // Product info
    const title = document.getElementById('productTitle');
    if (title) title.textContent = p.shortName || p.name;

    // Features
    const featuresList = document.getElementById('productFeatures');
    if (featuresList && p.features && p.features.length > 0) {
        featuresList.innerHTML = p.features.map(f => `<li>${f}</li>`).join('');
    }

    // Related products
    const relatedGrid = document.getElementById('relatedProducts');
    if (relatedGrid) {
        const related = PRODUCTS.filter(x => x.categorySlug === p.categorySlug && x.id !== p.id).slice(0, 3);
        relatedGrid.innerHTML = related.length > 0
            ? related.map(r => buildProductCard(r)).join('')
            : '<p style="color:var(--gray-500);">No related products found.</p>';
    }

    // Set page title
    document.title = `${p.name} — Minglu Lighting`;

    // WhatsApp button
    const whatsAppBtn = document.getElementById('productWhatsAppBtn');
    if (whatsAppBtn) {
        whatsAppBtn.href = `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent('Hi Minglu Lighting, I have a project and need a quote for: ' + p.name)}`;
    }
}

/* ===== Projects page ===== */
function initProjectsPage() {
    const container = document.getElementById('projectsContent');
    if (!container || typeof PROJECTS === 'undefined') return;

    const groups = {};
    PROJECTS.forEach(p => {
        if (!groups[p.category]) groups[p.category] = [];
        groups[p.category].push(p);
    });

    // Build flat list for lightbox navigation
    window._projectImages = [];
    let globalIdx = 0;

    let html = '';
    for (const [category, projects] of Object.entries(groups)) {
        html += `<h2 class="project-category-title">${category} Projects</h2>`;
        html += '<div class="project-grid">';
        projects.forEach((p) => {
            html += `
                <div class="project-card fade-in-up">
                    <div class="project-card-img" onclick="openLightbox(${globalIdx})" style="cursor:pointer;">
                        <img src="${p.image}" alt="${p.name}" loading="lazy" onerror="this.onerror=null;this.src='assets/images/placeholder.svg'">
                    </div>
                    <div class="project-card-body">
                        <h3>${p.name}</h3>
                        <div class="project-country">${p.country}</div>
                    </div>
                </div>`;
            window._projectImages.push({ src: p.image, name: p.name });
            globalIdx++;
        });
        html += '</div>';
    }
    container.innerHTML = html;
}

/* ===== Lightbox ===== */
let currentLightboxIndex = 0;

function openLightbox(index) {
    currentLightboxIndex = index;
    showLightboxImage();
    const overlay = document.getElementById('lightboxOverlay');
    overlay.classList.add('active');
    document.body.style.overflow = 'hidden';
}

function showLightboxImage() {
    const data = window._projectImages[currentLightboxIndex];
    if (!data) return;
    const lightboxImg = document.getElementById('lightboxImg');
    const lightboxCaption = document.getElementById('lightboxCaption');
    lightboxImg.src = data.src;
    lightboxImg.alt = data.name;
    if (lightboxCaption) lightboxCaption.textContent = data.name;
    // Update counter
    const counter = document.getElementById('lightboxCounter');
    if (counter) counter.textContent = `${currentLightboxIndex + 1} / ${window._projectImages.length}`;
}

function lightboxPrev(e) {
    e.stopPropagation();
    if (currentLightboxIndex > 0) {
        currentLightboxIndex--;
        showLightboxImage();
    }
}

function lightboxNext(e) {
    e.stopPropagation();
    if (currentLightboxIndex < window._projectImages.length - 1) {
        currentLightboxIndex++;
        showLightboxImage();
    }
}

function closeLightbox() {
    const overlay = document.getElementById('lightboxOverlay');
    overlay.classList.remove('active');
    document.body.style.overflow = '';
}

document.addEventListener('keydown', (e) => {
    const overlay = document.getElementById('lightboxOverlay');
    if (!overlay || !overlay.classList.contains('active')) return;
    if (e.key === 'Escape') closeLightbox();
    if (e.key === 'ArrowLeft') lightboxPrev(e);
    if (e.key === 'ArrowRight') lightboxNext(e);
});

/* ===== Gallery image switch (product detail page) ===== */
function switchGalleryImage(idx, thumbEl) {
    const mainImg = document.getElementById('productMainImg');
    // 以被点击缩略图自身的图片为准：galleryImages 建库时会跳过与主图重复的项，
    // 直接按 idx 取值会与 DOM 顺序错位，表现为“点这张却显示下一张”。
    const thumbImg = thumbEl ? thumbEl.querySelector('img') : null;
    const src = (thumbImg && thumbImg.getAttribute('src')) || galleryImages[idx];
    if (mainImg && src) {
        mainImg.style.opacity = '0';
        setTimeout(() => {
            mainImg.src = src;
            mainImg.style.opacity = '1';
        }, 150);
        const pos = galleryImages.indexOf(src);
        currentGalleryIndex = pos >= 0 ? pos : idx;
    }
    // Update active thumbnail
    document.querySelectorAll('.gallery-thumb').forEach(t => t.classList.remove('active'));
    if (thumbEl) thumbEl.classList.add('active');
}

/* ===== Gallery arrow navigation ===== */
function changeGalleryImage(dir) {
    if (galleryImages.length <= 1) return;
    currentGalleryIndex += dir;
    if (currentGalleryIndex < 0) currentGalleryIndex = galleryImages.length - 1;
    if (currentGalleryIndex >= galleryImages.length) currentGalleryIndex = 0;
    
    const mainImg = document.getElementById('productMainImg');
    if (mainImg && galleryImages[currentGalleryIndex]) {
        mainImg.style.opacity = '0';
        setTimeout(() => {
            mainImg.src = galleryImages[currentGalleryIndex];
            mainImg.style.opacity = '1';
        }, 150);
    }
    
    // Update active thumbnail（按图片地址匹配，避免重复缩略图导致高亮错位）
    const activeSrc = galleryImages[currentGalleryIndex];
    let activeThumb = null;
    document.querySelectorAll('.gallery-thumb').forEach(t => {
        const im = t.querySelector('img');
        const hit = !!im && im.getAttribute('src') === activeSrc;
        t.classList.toggle('active', hit);
        if (hit && !activeThumb) activeThumb = t;
    });

    // Scroll thumbnail into view
    if (activeThumb) {
        activeThumb.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
    }
}

/* ===== Thumbnail scroll arrows ===== */
function scrollThumbnails(dir) {
    const thumbsContainer = document.getElementById('galleryThumbs');
    if (!thumbsContainer) return;
    const scrollAmount = 200;
    thumbsContainer.scrollBy({ left: dir * scrollAmount, behavior: 'smooth' });
}

/* ===== Touch swipe for mobile gallery ===== */
function initGallerySwipe() {
    const gallery = document.querySelector('.gallery-main');
    if (!gallery || galleryImages.length <= 1) return;

    let startX = 0, startY = 0, diffX = 0, diffY = 0;
    const threshold = 50; // minimum swipe distance in px

    gallery.addEventListener('touchstart', (e) => {
        startX = e.touches[0].clientX;
        startY = e.touches[0].clientY;
        diffX = 0;
        diffY = 0;
    }, { passive: true });

    gallery.addEventListener('touchmove', (e) => {
        diffX = e.touches[0].clientX - startX;
        diffY = e.touches[0].clientY - startY;
    }, { passive: true });

    gallery.addEventListener('touchend', () => {
        if (Math.abs(diffX) > Math.abs(diffY) && Math.abs(diffX) > threshold) {
            if (diffX > 0) {
                changeGalleryImage(-1); // swipe right → previous
            } else {
                changeGalleryImage(1);  // swipe left → next
            }
        }
    });
}

/* ===== Contact form → WhatsApp redirect ===== */
function initContactForm() {
    const form = document.getElementById('contactForm');
    if (!form) return;
    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const name = form.querySelector('[name="name"]')?.value || '';
        const email = form.querySelector('[name="email"]')?.value || '';
        const phone = form.querySelector('[name="phone"]')?.value || '';
        const category = form.querySelector('[name="category"]')?.value || '';
        const message = form.querySelector('[name="message"]')?.value || '';

        const text = `Hello Minglu Lighting,%0A%0A*New Inquiry*%0AName: ${name}%0AEmail: ${email}%0APhone: ${phone}%0AProduct Category: ${category}%0A%0A*Message:*%0A${message}`;
        const waHref = `https://wa.me/${WHATSAPP_NUMBER}?text=${text}`;
        // 联系表单提交也计入 WhatsApp 点击统计（来源记为 contact_form）
        var formPayload = buildWaClickPayload(null, 'contact_form', category ? 'Contact form · ' + category : 'Contact form');
        formPayload.btnText = 'Contact form';
        sendWaClick(formPayload);
        window.open(waHref, '_blank');
    });
}

/* ===== Animated counters (stats bar) ===== */
function initStatsCounters() {
    const statsData = [
        { el: 'statYears', target: 12, suffix: '+' },
        { el: 'statCountries', target: 30, suffix: '+' },
        { el: 'statProjects', target: 500, suffix: '+' },
        { el: 'statProducts', target: 50000, suffix: '+', format: true },
    ];
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (!entry.isIntersecting) return;
            statsData.forEach(stat => {
                const el = document.getElementById(stat.el);
                if (!el || el.dataset.animated) return;
                el.dataset.animated = '1';
                const duration = 2000;
                const start = performance.now();
                function update(now) {
                    const elapsed = now - start;
                    const progress = Math.min(elapsed / duration, 1);
                    const eased = 1 - Math.pow(1 - progress, 3);
                    const current = Math.floor(eased * stat.target);
                    el.textContent = (stat.format ? current.toLocaleString() : current) + (stat.suffix || '');
                    if (progress < 1) requestAnimationFrame(update);
                    else el.textContent = (stat.format ? stat.target.toLocaleString() : stat.target) + (stat.suffix || '');
                }
                requestAnimationFrame(update);
            });
            observer.unobserve(entry.target);
        });
    }, { threshold: 0.3 });

    const statsBar = document.querySelector('.stats-bar');
    if (statsBar) observer.observe(statsBar);
}

/* ===== Footer product links ===== */
function buildFooterProductLinks() {
    const container = document.getElementById('footerProductLinks');
    if (!container || typeof CATEGORIES === 'undefined') return;
    const base = (window.location.pathname.includes('/product/') || window.location.pathname.includes('/blog/') || window.location.pathname.includes('/category/')) ? '../' : '';
    container.innerHTML = CATEGORIES.map(c =>
        `<a href="${base}category/${c.slug}.html">${c.name}</a>`
    ).join('');
}

/* ===== Init ===== */
/* ===== Google Ads + GA4 Conversion Tracking ===== */
var GOOGLE_ADS_SEND_TO = 'AW-18267116692/ONaACOu2sswcEJSpuIZE';
var LEAD_CONVERSION_KEY = 'minglu_lead_fired';

/**
 * 记录一次询盘转化。
 * 同时打两个通道：
 *   1) GA4  —— generate_lead 事件（可在 GA4 标记为「关键事件」并导入 Google Ads）
 *   2) Ads  —— conversion 事件 + send_to 转化 ID（web 标签直发，gclid 归因更准）
 * 注意：若日后在 Ads 后台把 GA4 关键事件也导入为「主要」转化，
 *       需把这里的 Ads conversion 降为「次要」或停用，否则会重复计数。
 *       详见 marketing/ads-tracking-guide.md
 */
function trackConversion(value, currency) {
    if (typeof gtag !== 'function') return;
    var v = (typeof value !== 'undefined' && value !== null) ? value : 1.0;
    var c = currency || 'USD';

    // 1) GA4 通道：generate_lead 关键事件
    gtag('event', 'generate_lead', {
        'event_category': 'engagement',
        'event_label': 'whatsapp_click',
        'value': v,
        'currency': c
    });

    // 2) Ads 通道：web 标签直发转化
    gtag('event', 'conversion', {
        'send_to': GOOGLE_ADS_SEND_TO,
        'value': v,
        'currency': c
    });
}

/**
 * 同一会话内只记一次询盘转化，防止用户反复点击造成重复计数。
 * 用 sessionStorage 而非 localStorage：跨会话的新访问仍应被计为新转化。
 */
function trackConversionOnce() {
    try {
        if (sessionStorage.getItem(LEAD_CONVERSION_KEY)) return false;
        sessionStorage.setItem(LEAD_CONVERSION_KEY, '1');
    } catch (e) {
        // 隐私模式下 sessionStorage 可能不可用，降级为每次都记
    }
    return true;
}

/* ===== WhatsApp click analytics -> /api/wa-click (Worker) =====
 * 每次点击 wa.me 链接都上报：来源页面、按钮位置、意向产品（链接 text 参数里的
 * "need a quote for: X"）、referrer、UTM、设备与语言。后端负责去重（同一访客
 * 15 分钟内重复点击同一按钮/产品只发一封邮件）与实时邮件通知。
 */
var WA_TRACK_SESSION_KEY = 'ml_sid';

function waRandHex(bytes) {
    var s = '';
    try {
        var arr = new Uint8Array(bytes);
        (window.crypto || window.msCrypto).getRandomValues(arr);
        for (var i = 0; i < arr.length; i++) s += ('0' + arr[i].toString(16)).slice(-2);
        return s;
    } catch (e) {
        while (s.length < bytes * 2) s += Math.floor(Math.random() * 16).toString(16);
        return s;
    }
}

function waSessionId() {
    try {
        var v = sessionStorage.getItem(WA_TRACK_SESSION_KEY);
        if (!v) { v = waRandHex(8); sessionStorage.setItem(WA_TRACK_SESSION_KEY, v); }
        return v;
    } catch (e) { return 'na'; }
}

function waPageType() {
    var p = window.location.pathname;
    if (p === '/' || p === '/index.html') return 'home';
    if (p.indexOf('/product/') === 0) return 'product';
    if (p.indexOf('/category/') === 0) return 'category';
    if (p.indexOf('/blog/') === 0) return 'blog';
    if (p === '/products.html') return 'products';
    return 'other';
}

function waPlacement(a) {
    var has = function (c) { return !!(a.classList && a.classList.contains(c)); };
    if (has('whatsapp-float')) return 'float';
    if (has('btn-whatsapp-lg')) return 'product_cta';
    if (has('btn-whatsapp')) return 'card';
    if (a.closest) {
        if (a.closest('footer, .footer')) return 'footer';
        if (a.closest('header, .header')) return 'header';
    }
    if (has('btn-primary') || has('btn-wa') || has('btn-outline')) return 'cta';
    return 'link';
}

function waTopicFromHref(href) {
    try {
        var u = new URL(href, window.location.href);
        var text = u.searchParams.get('text') || '';
        var m = text.match(/need a quote for:\s*([\s\S]+)$/i);
        if (m && m[1].trim()) return m[1].replace(/\s+/g, ' ').trim();
    } catch (e) {}
    return '';
}

function waDevice() {
    var w = window.innerWidth || 1024;
    if (w < 768) return 'mobile';
    if (w < 1024) return 'tablet';
    return 'desktop';
}

function waUtmString() {
    try {
        var q = new URLSearchParams(window.location.search);
        var out = [];
        ['source', 'medium', 'campaign', 'term', 'content'].forEach(function (k) {
            var v = q.get('utm_' + k);
            if (v) out.push(k + '=' + String(v).slice(0, 40));
        });
        return out.join(', ');
    } catch (e) { return ''; }
}

function buildWaClickPayload(a, placementOverride, topicOverride) {
    var href = a ? (a.getAttribute('href') || '') : '';
    var placement = placementOverride || (a ? waPlacement(a) : 'link');
    var pageType = waPageType();
    var h1 = document.querySelector('h1');
    var topic = topicOverride || waTopicFromHref(href);
    if (!topic && pageType === 'product' && h1 && h1.textContent.trim()) {
        // 悬浮按钮 / 无预填文案的链接：用产品页 H1 作为意向产品
        topic = h1.textContent.trim();
    }
    if (!topic) topic = 'General inquiry';
    var ref = document.referrer || '';
    if (ref && ref.indexOf(window.location.origin) === 0) {
        ref = ref.slice(window.location.origin.length);
    }
    return {
        v: 1,
        page: window.location.pathname,
        pageType: pageType,
        pageTitle: (document.title || '').slice(0, 120),
        topic: String(topic).replace(/\s+/g, ' ').trim().slice(0, 140),
        btn: placement,
        btnText: a ? (a.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40) : '',
        ref: ref.slice(0, 200),
        utm: waUtmString(),
        lang: navigator.language || '',
        dev: waDevice(),
        sid: waSessionId()
    };
}

function sendWaClick(payload) {
    var body = JSON.stringify(payload);
    try {
        if (navigator.sendBeacon) {
            var blob = new Blob([body], { type: 'application/json' });
            if (navigator.sendBeacon('/api/wa-click', blob)) return;
        }
    } catch (e) {}
    try {
        fetch('/api/wa-click', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: body,
            keepalive: true
        }).catch(function () {});
    } catch (e) {}
}

function initWhatsAppTracking() {
    // 捕获阶段监听，避免被其它点击处理器阻断；卡片按钮为动态生成，统一用事件委托
    document.addEventListener('click', function (e) {
        var a = e.target && e.target.closest ? e.target.closest('a[href*="wa.me"]') : null;
        if (!a) return;
        sendWaClick(buildWaClickPayload(a));
    }, true);
}

function initConversionTracking() {
    // 监听所有 WhatsApp (wa.me) 链接点击 —— 事件委托捕获动态生成的卡片按钮
    document.addEventListener('click', function(e) {
        var a = e.target.closest ? e.target.closest('a[href*="wa.me"]') : null;
        if (!a) return;

        // 防止一次点击同时命中多个监听器导致重复上报
        if (a.__mingluLeadTracked) return;
        a.__mingluLeadTracked = true;

        if (trackConversionOnce()) {
            trackConversion();
        }
    });
}

document.addEventListener('DOMContentLoaded', () => {
    initHeaderScroll();
    initMobileMenu();
    buildCategoryDropdown();
    buildCategoryCards();
    renderFeaturedProducts();
    initProductsPage();
    initProductDetailPage();
    initContactForm();
    buildFooterProductLinks();
    initStatsCounters();
    initProjectsPage();
    initHeroCarousel();
    initBackToTop();
    initConversionTracking();
    initWhatsAppTracking();
    initCookieConsent();
});

/* ============ Back to Top ============ */
function initBackToTop() {
    var btn = document.createElement('button');
    btn.className = 'back-to-top';
    btn.setAttribute('aria-label', 'Back to top');
    btn.innerHTML = '<span class="arrow">\u2191</span><span>TOP</span>';
    btn.title = 'Back to top';
    document.body.appendChild(btn);

    var whatsapp = document.querySelector('.whatsapp-float');
    var ticking = false;
    function update() {
        var scrolled = window.scrollY > 300;
        if (scrolled) {
            btn.classList.add('visible');
            if (whatsapp) whatsapp.classList.add('shift-left');
        } else {
            btn.classList.remove('visible');
            if (whatsapp) whatsapp.classList.remove('shift-left');
        }
        ticking = false;
    }

    // Check on load
    update();

    window.addEventListener('scroll', function() {
        if (!ticking) {
            requestAnimationFrame(update);
            ticking = true;
        }
    }, { passive: true });

    btn.addEventListener('click', function() {
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });
}

/* ===== Cookie Consent Banner ===== */
function initCookieConsent() {
    var banner = document.getElementById('cookieBanner');
    if (!banner) return;
    var choice = null;
    try { choice = localStorage.getItem('cookie_consent'); } catch (e) {}
    if (choice === 'accepted' || choice === 'declined') return;
    var container = banner.querySelector('.container');
    var accept = banner.querySelector('.cookie-btn');
    if (container && accept && !banner.querySelector('.cookie-actions')) {
        var actions = document.createElement('div');
        actions.className = 'cookie-actions';
        var decline = document.createElement('button');
        decline.type = 'button';
        decline.className = 'cookie-btn cookie-decline';
        decline.textContent = 'Decline';
        decline.addEventListener('click', function() { declineCookies(); });
        actions.appendChild(decline);
        actions.appendChild(accept);
        container.appendChild(actions);
    }
    setTimeout(function() { banner.classList.add('show'); document.body.classList.add('cookie-active'); }, 500);
}
function hideCookieBanner() {
    var banner = document.getElementById('cookieBanner');
    if (banner) { banner.classList.remove('show'); }
    document.body.classList.remove('cookie-active');
}
function updateCookieConsent(state) {
    if (typeof gtag === 'function') {
        gtag('consent', 'update', {
            'ad_storage': state,
            'analytics_storage': state,
            'ad_user_data': state,
            'ad_personalization': state
        });
    }
}
function acceptCookies() {
    try { localStorage.setItem('cookie_consent', 'accepted'); } catch (e) {}
    updateCookieConsent('granted');
    hideCookieBanner();
}
function declineCookies() {
    try { localStorage.setItem('cookie_consent', 'declined'); } catch (e) {}
    updateCookieConsent('denied');
    hideCookieBanner();
}
// Expose globally
window.acceptCookies = acceptCookies;
window.declineCookies = declineCookies;
