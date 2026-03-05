"""
bump.py — Remontée quotidienne des annonces
============================================
Se connecte sur super-parrain.com ET 1parrainage.com
et remonte toutes les annonces sans toucher au texte.
Tourne tous les jours à 18h via GitHub Actions (pas besoin du PC).
"""

import asyncio
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

# ─────────────────────────────────────────────────────────────
# CONFIGURATION
# Localement : modifiez ici
# Sur GitHub  : ces valeurs viennent des Secrets (automatique)
# ─────────────────────────────────────────────────────────────
EMAIL    = os.environ.get("SP_USERNAME", "steph59243@hotmail.fr")
PASSWORD = os.environ.get("SP_PASSWORD", "SStephane59!")

# ── super-parrain.com — 5 annonces ───────────────────────────
SP_BASE    = "https://www.super-parrain.com"
SP_ANNONCES = [
    ("corum-lepargne-3",  "corum"),
    ("fortuneo",          "fortuneo"),
    ("totalenergies",     "totalenergies"),
    ("assurancevie-com",  "assurancevie"),
    ("airbnb-1",          "airbnb"),
]

# ── 1parrainage.com — 4 annonces ─────────────────────────────
OP_BASE    = "https://www.1parrainage.com"
OP_ANNONCES = [
    ("corum-l-epargne",  "corum"),
    ("fortuneo",         "fortuneo"),
    ("assurancevie-com", "assurancevie"),
    ("totalenergies",    "totalenergies"),
]
# ─────────────────────────────────────────────────────────────

LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
log_file = LOG_DIR / f"bump_{datetime.now():%Y-%m-%d}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.FileHandler(log_file, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("bump")


# ═══════════════════════════════════════════════════════════════
#  SUPER-PARRAIN.COM
# ═══════════════════════════════════════════════════════════════
async def sp_login(page):
    log.info("[super-parrain] Connexion...")
    await page.goto(f"{SP_BASE}/login", wait_until="networkidle")
    try:
        btn = page.locator("text=OK, tout accepter").first
        if await btn.is_visible(timeout=3000):
            await btn.click()
            await page.wait_for_timeout(600)
    except Exception:
        pass
    await page.locator('input[name="_username"]').fill(EMAIL)
    await page.locator('input[name="_password"]').fill(PASSWORD)
    await page.locator('input[name="_password"]').press("Enter")
    await page.wait_for_load_state("networkidle")
    await page.wait_for_timeout(1500)
    if "/login" in page.url:
        log.error("[super-parrain] Connexion échouée.")
        return False
    log.info("[super-parrain] Connecté ✓")
    return True


async def sp_bump_annonce(page, slug, image_kw):
    """Ouvre l'annonce → Modifier → Enregistrer sans changer le texte."""
    await page.goto(f"{SP_BASE}/tableau-de-bord", wait_until="networkidle")

    # Cliquer sur l'annonce
    for sel in [f"a[href*='{slug}']",
                f"img[src*='{image_kw}'] >> xpath=ancestor::a",
                f"img[alt*='{image_kw}'] >> xpath=ancestor::a"]:
        try:
            el = page.locator(sel).first
            if await el.is_visible(timeout=3000):
                await el.click()
                await page.wait_for_load_state("networkidle")
                break
        except Exception:
            continue

    # Modifier
    for sel in ["a:has-text('Modifier')", "button:has-text('Modifier')", "a[href*='edit']"]:
        try:
            el = page.locator(sel).first
            if await el.is_visible(timeout=3000):
                await el.click()
                await page.wait_for_load_state("networkidle")
                break
        except Exception:
            continue

    # Enregistrer (sans rien changer)
    for sel in ["button[type='submit']", "input[type='submit']",
                "button:has-text('Enregistrer')", "button:has-text('Sauvegarder')",
                "button:has-text('Valider')"]:
        try:
            el = page.locator(sel).first
            if await el.is_visible(timeout=3000):
                await el.click()
                await page.wait_for_load_state("networkidle")
                return True
        except Exception:
            continue
    return False


# ═══════════════════════════════════════════════════════════════
#  1PARRAINAGE.COM
# ═══════════════════════════════════════════════════════════════
async def op_login(page):
    log.info("[1parrainage] Connexion...")
    await page.goto(f"{OP_BASE}/login", wait_until="networkidle")
    await page.wait_for_timeout(1000)

    # Déjà connecté ?
    try:
        if await page.locator("text=Se déconnecter").is_visible(timeout=2000):
            log.info("[1parrainage] Déjà connecté ✓")
            return True
    except Exception:
        pass

    # Email — placeholder "EMAIL"
    for sel in ['input[placeholder="EMAIL"]', 'input[placeholder="Email"]',
                'input[type="email"]', 'input[name="email"]', 'input[name="username"]']:
        try:
            el = page.locator(sel).first
            if await el.is_visible(timeout=2000):
                await el.fill(EMAIL)
                break
        except Exception:
            continue

    # Mot de passe — placeholder "MOT DE PASSE"
    for sel in ['input[placeholder="MOT DE PASSE"]', 'input[placeholder="Mot de passe"]',
                'input[type="password"]', 'input[name="password"]']:
        try:
            el = page.locator(sel).first
            if await el.is_visible(timeout=2000):
                await el.fill(PASSWORD)
                break
        except Exception:
            continue

    # Bouton "Je me connecte"
    for sel in ["button:has-text('Je me connecte')", "button[type='submit']",
                "input[type='submit']"]:
        try:
            el = page.locator(sel).first
            if await el.is_visible(timeout=2000):
                await el.click()
                break
        except Exception:
            continue

    await page.wait_for_load_state("networkidle")
    await page.wait_for_timeout(2000)

    # Vérification : "Se déconnecter" visible = connecté
    try:
        if await page.locator("text=Se déconnecter").is_visible(timeout=3000):
            log.info("[1parrainage] Connecté ✓")
            return True
    except Exception:
        pass

    if "/login" not in page.url:
        log.info(f"[1parrainage] Connecté ✓ ({page.url})")
        return True

    log.error("[1parrainage] Connexion échouée.")
    return False



async def op_bump_annonce(page, slug, image_kw):
    """Bump une annonce sur 1parrainage.com."""
    await page.goto(f"{OP_BASE}/espace_parrain/parrainages/", wait_until="networkidle")

    for sel in [f"a[href*='{slug}']",
                f"img[src*='{image_kw}'] >> xpath=ancestor::a",
                f"img[alt*='{image_kw}'] >> xpath=ancestor::a"]:
        try:
            el = page.locator(sel).first
            if await el.is_visible(timeout=3000):
                await el.click()
                await page.wait_for_load_state("networkidle")
                break
        except Exception:
            continue

    for sel in ["a:has-text('Modifier')", "a:has-text('Éditer')",
                "button:has-text('Modifier')", "a[href*='edit']", "a[href*='modifier']"]:
        try:
            el = page.locator(sel).first
            if await el.is_visible(timeout=3000):
                await el.click()
                await page.wait_for_load_state("networkidle")
                break
        except Exception:
            continue

    for sel in ["button[type='submit']", "input[type='submit']",
                "button:has-text('Enregistrer')", "button:has-text('Valider')",
                "button:has-text('Sauvegarder')"]:
        try:
            el = page.locator(sel).first
            if await el.is_visible(timeout=3000):
                await el.click()
                await page.wait_for_load_state("networkidle")
                return True
        except Exception:
            continue
    return False


# ═══════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════
async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
        )
        page = await browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
        )
        succes = 0
        total  = len(SP_ANNONCES) + len(OP_ANNONCES)

        try:
            # ── SUPER-PARRAIN ────────────────────────────────────
            log.info("━" * 45)
            log.info("SUPER-PARRAIN.COM")
            log.info("━" * 45)
            if await sp_login(page):
                for slug, image_kw in SP_ANNONCES:
                    ok = await sp_bump_annonce(page, slug, image_kw)
                    status = "✓" if ok else "✗"
                    log.info(f"  {status} {slug}")
                    if ok:
                        succes += 1
                    await page.wait_for_timeout(1000)

            # ── 1PARRAINAGE ──────────────────────────────────────
            log.info("━" * 45)
            log.info("1PARRAINAGE.COM")
            log.info("━" * 45)
            if await op_login(page):
                for slug, image_kw in OP_ANNONCES:
                    ok = await op_bump_annonce(page, slug, image_kw)
                    status = "✓" if ok else "✗"
                    log.info(f"  {status} {slug}")
                    if ok:
                        succes += 1
                    await page.wait_for_timeout(1000)

        except Exception as exc:
            log.exception(f"Erreur : {exc}")
        finally:
            await browser.close()

        log.info(f"Résultat final : {succes}/{total} annonces remontées")
        return succes > 0


def main_entry():
    log.info("=" * 45)
    log.info(f"Démarrage — {datetime.now():%d/%m/%Y %H:%M:%S}")
    success = asyncio.run(main())
    log.info(f"{'SUCCÈS' if success else 'ÉCHEC'}")
    log.info("=" * 45)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main_entry()
