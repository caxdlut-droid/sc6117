"""Optional publisher-supplied M9 storefront and support sections."""
from .common import E, safe_source_url
from .schemas import LandingOptions


def page_link(link, class_name=""):
    if link is None or not link.label.strip():
        return ""
    return f'<a class="{class_name}" href="{E(link.url)}">{E(link.label.strip())}</a>'


def storefront(options: LandingOptions, page_title: str) -> dict[str, str]:
    announcement = (f'<p class="announcement">{E(options.announcement.strip())}</p>'
                    if options.announcement.strip() else "")
    breadcrumb_links = "".join(
        f'<li>{page_link(link)}</li>' for link in options.breadcrumbs if link.label.strip()
    )
    breadcrumbs = (f'<nav class="breadcrumbs" aria-label="Breadcrumb"><ol>{breadcrumb_links}'
                   f'<li aria-current="page">{page_title}</li></ol></nav>' if breadcrumb_links else "")
    gallery = ""
    if options.images:
        panels = "".join(
            f'<img class="gallery-photo" src="{E(image.url)}" alt="{E(image.alt)}"'
            + (' hidden loading="lazy"' if number > 1 else ' fetchpriority="high"')
            + ' decoding="async" referrerpolicy="no-referrer">'
            for number, image in enumerate(options.images, 1)
        )
        controls = ""
        if len(options.images) > 1:
            controls = '<div class="gallery-controls" role="group" aria-label="Choose product image">' + "".join(
                f'<button type="button" data-image="{index}" aria-pressed="{str(index == 0).lower()}" '
                f'aria-label="Show image {index + 1}: {E(image.alt)}">{index + 1}</button>'
                for index, image in enumerate(options.images)
            ) + '</div>'
        gallery = f'<section class="product-gallery" aria-label="Product images">{panels}{controls}</section>'

    offer = ""
    if options.offer and options.offer.description.strip() and options.offer.code.strip():
        offer = (f'<div class="offer"><p>{E(options.offer.description.strip())}</p>'
                 f'<code id="offer-code">{E(options.offer.code.strip())}</code> '
                 '<button id="copy-offer" type="button">Copy code</button>'
                 '<small id="copy-status" role="status"></small></div>')

    faq = "".join(
        f'<details><summary>{E(item.question)}</summary><p>{E(item.answer)}</p></details>'
        for item in options.faq if item.question.strip() and item.answer.strip()
    )
    contact = page_link(options.contact)
    support = f'<section id="support"><h2>Questions?</h2>{contact}{faq}</section>' if contact or faq else ""
    return {"announcement": announcement, "breadcrumbs": breadcrumbs, "gallery": gallery,
            "offer": offer, "support": support}


def difference_section(options: LandingOptions, report: dict) -> str:
    if options.differentiation.strip():
        return f'<section class="difference"><h2>Why choose us</h2><p>{E(options.differentiation.strip())}</p></section>'

    for pain in report.get("pains") or []:
        fit = pain.get("fit") or {}
        if not (fit.get("matches_idea") or fit.get("idea_relation") == "same_problem"):
            continue
        gaps = (pain.get("competitor_scan") or {}).get("gaps") or []
        for gap in gaps:
            if gap.get("gap"):
                url = safe_source_url(gap.get("source_url") or "")
                source = f' <a href="{E(url)}">Source</a>' if url else ""
                return (f'<section class="difference"><h2>What we’re exploring</h2>'
                        f'<p>{E(gap["gap"])}{source}</p></section>')
    return ""


STOREFRONT_CSS = """
.announcement{padding:9px 16px;text-align:center;font-weight:400;color:var(--fg);background:var(--tint);font-size:.88rem}
.breadcrumbs ol{display:flex;flex-wrap:wrap;gap:6px 12px;padding:0;list-style:none;margin:16px 0 0;font-size:.86rem}
.breadcrumbs li+li::before{content:"/";color:var(--muted);padding-right:12px}
.product-hero{display:grid;grid-template-columns:minmax(0,1.18fr) minmax(0,.82fr);gap:clamp(20px,5vw,72px);align-items:center;margin:24px 0}
.preview-has-gallery>.hero{display:block;padding-block:24px}
.preview-has-gallery .workflow,.preview-has-gallery .service-panel{margin-top:0}
.preview-has-gallery .editorial-hero .problem{border-inline-start:0;padding-inline-start:0}
.product-gallery,.editorial-image{min-width:0}
.editorial-image{margin:0}.editorial-image img{display:block;width:100%;aspect-ratio:3/2;object-fit:cover;border-radius:var(--surface-radius)}
.editorial-image figcaption{margin-top:5px;font-size:.78rem;color:var(--muted)}
.gallery-photo{display:block;width:100%;aspect-ratio:5/4;object-fit:contain;background:var(--card);border-radius:var(--surface-radius);animation:show-photo .18s ease-out}
.gallery-photo[hidden]{display:none}
@keyframes show-photo{from{opacity:.55}to{opacity:1}}
@media(prefers-reduced-motion:reduce){.gallery-photo{animation:none}}
.gallery-controls{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
.gallery-controls button,#copy-offer{font-size:.85rem;padding:7px 11px;color:var(--accent);background:var(--card);border:1px solid var(--line)}
.gallery-controls [aria-pressed=true]{color:var(--button-ink);background:var(--accent)}
.difference,#support{padding:clamp(20px,4vw,42px) 0;border-bottom:1px solid var(--line)}
.difference h2,#support h2{margin-bottom:12px}
#support details{padding:10px 0;border-top:1px solid var(--line);max-width:70ch}
#support summary{cursor:pointer}
.help-links{margin-top:10px;font-size:.9rem}
.help-links a+a{margin-inline-start:12px}
.offer{margin-top:16px;background:var(--tint);padding:12px;border-radius:8px;max-width:420px}
.offer code{user-select:all}.offer small{display:block}.offer p{margin-bottom:4px}
@media(min-width:741px){
 body[data-style=community] .product-hero:has(.editorial-image){grid-template-columns:minmax(0,.88fr) minmax(0,1.12fr)}
 body[data-style=community] .product-hero:has(.editorial-image) .hero-proof{grid-column:2;grid-row:1}
 body[data-style=community] .product-hero:has(.editorial-image) .intro{grid-column:1;grid-row:1}
 body[data-style=studio] .editorial-image img{border-radius:6px}
}
@media(max-width:740px){.product-hero{grid-template-columns:minmax(0,1fr)}}
"""

STOREFRONT_SCRIPT = """
const photoButtons = [...document.querySelectorAll('[data-image]')];
const photos = [...document.querySelectorAll('.gallery-photo')];
photoButtons.forEach((button, index) => button.addEventListener('click', () => {
  photos.forEach((photo, i) => {photo.hidden = i !== index;});
  photoButtons.forEach((item, i) => item.setAttribute('aria-pressed', String(i === index)));
}));
const copyOffer = document.getElementById('copy-offer');
copyOffer?.addEventListener('click', async () => {
  const code = document.getElementById('offer-code');
  const status = document.getElementById('copy-status');
  try {
    await navigator.clipboard.writeText(code.textContent);
    status.textContent = 'Code copied.';
  } catch {
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents(code);
    selection.removeAllRanges();
    selection.addRange(range);
    status.textContent = 'Code selected. Copy it using your device.';
  }
});
"""
