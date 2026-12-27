# Publishing Daily News Snippets as an Official Website & Play Store App

Everything in the web app is already pre-configured for **Progressive Web App (PWA)** installation, **Android Trusted Web Activity (TWA)** packaging, and **Google Play Store** compliance:

- Full Web App Manifest: `/manifest.webmanifest`
- PNG & maskable adaptive icons: `/static/icons/icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon.png`, `favicon-32.png`
- Service worker with offline fallback: `/sw.js` & `/offline`
- Mandatory Play Store legal pages: `/privacy`, `/terms`, `/about`
- SEO assets: `/robots.txt`, `/sitemap.xml`, Open Graph & Twitter tags
- Digital Asset Links endpoint (auto-served from env vars): `/.well-known/assetlinks.json`
- Pre-configured Bubblewrap manifest: `twa-manifest.json`

---

## 1. Attach Your Official Custom Domain (Optional, Recommended)

1. Buy a domain from any registrar (e.g., Cloudflare Registrar, Namecheap, Porkbun).
2. In Railway → `daily-news-snippets` → **Settings → Networking → Custom Domain**, add your domain (e.g., `dailynewssnippets.com`).
3. Add the CNAME / TXT DNS records Railway shows at your registrar.
4. Set the Railway environment variable `SITE_URL=https://yourdomain.com` (and update `host` / URLs in `twa-manifest.json`).

---

## 2. Generate the Signed Android App Bundle (`.aab`)

### Option A — Fastest, No Local Setup (PWABuilder)
1. Go to https://www.pwabuilder.com
2. Enter your live URL: `https://daily-news-snippets-production.up.railway.app` (or your custom domain).
3. Click **Package for stores → Android → Generate Package**.
4. Use these settings:
   - **Package ID:** `com.dailynewssnippets.app`
   - **App name:** `Daily News Snippets`
   - **Launcher name:** `DailyNews`
   - **Version:** `1.0.0` (version code `1`)
   - **Display mode:** Standalone
5. Download the ZIP. Inside you'll get:
   - `Daily News Snippets.aab` (upload this to Google Play Console)
   - `signing.keystore` (**keep this safe and private — never commit it to GitHub!**)
   - `assetlinks.json` (contains your SHA-256 fingerprint)

### Option B — Command Line (Bubblewrap)
```bash
npm i -g @bubblewrap/cli
bubblewrap build
```
*(Uses the included `twa-manifest.json` directly.)*

---

## 3. Remove the Browser Address Bar (Digital Asset Links)

Copy the `SHA-256` certificate fingerprint from your signing key (or Google Play Console → **App Integrity → App signing key certificate** after upload) and set these environment variables in Railway:

```env
ANDROID_PACKAGE_NAME=com.dailynewssnippets.app
ANDROID_SHA256_FINGERPRINTS=AA:BB:CC:...
```

Your live app immediately serves the verified file at `/.well-known/assetlinks.json` with no code edits required.

---

## 4. Publish on Google Play Console

1. Register a **Google Play Developer** account at https://play.google.com/console ($25 one-time fee + ID verification).
2. Click **Create app**:
   - Name: `Daily News Snippets`
   - Default language: English
   - App type: **App** (Free)
3. Complete the required sections:
   - **Privacy Policy URL:** `https://daily-news-snippets-production.up.railway.app/privacy` (or your custom domain)
   - **App icon:** upload `app/static/icons/icon-512.png`
   - **Feature graphic:** 1024×500 PNG banner
   - **Phone screenshots:** at least 2 screenshots captured from the live app
   - **Data safety:** No personal data collected for accounts or ads
   - **Content rating:** Complete the short IARC questionnaire (News / Aggregator)
4. Upload the `.aab` file to **Testing → Closed testing** (new personal accounts must complete Google's 14-day closed test with 12 testers before Production access) or **Production**.
5. Submit for review!
