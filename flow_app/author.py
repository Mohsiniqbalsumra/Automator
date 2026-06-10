"""
Author / founder info shown on the About page.

>>> Edit this file directly to change your bio, contact info, and social
>>> media links.  All fields are optional except `name`.

`social` is a list of (label, icon_name, url) tuples — the icon_name must
match an entry in `flow_app/icons.py`.  Available social icons:

    twitter   (X)
    youtube
    instagram
    github
    linkedin
    discord
    mail      (use a mailto: URL)
    globe     (personal website)

To add more icons, drop a feather-style SVG into `ICONS` in `icons.py`.

Set an entry's `url` to an empty string to hide it.
"""

AUTHOR = {
    # ── identity ───────────────────────────────────────────────────────── #
    "name":   "@Murlee",
    "title":  "Founder & Developer",
    "avatar": "@mohsin",        # icon name from icons.py

    # ── short bio (rich text / basic HTML accepted) ───────────────────── #
    "bio": (
        "Solo-built <b>Automator</b> from scratch — Python + PyQt6, Win32 "
        "input, liquid-glass UI, offline AI helper.<br><br>"
        "<i>I'm a developer, AI engineer, and self-made entrepreneur who turns ideas into polished products. Web, mobile, and software — built end-to-end — plus the AI automations, custom prompts, and AI-generated images and video that give brands an edge. I also scale Amazon brands with profitable PPC and ship on Google Cloud. If it can be built or automated, I'll figure it out and ship it."
        "<code>flow_app/author.py</code> and the About page picks it up.</i>"
    ),

    # ── headline links ─────────────────────────────────────────────────── #
    "contact": "Mohsiniqbalsumra@gmail.com",
    "website": "https://mindegame.infinityfreeapp.com",                # e.g. "https://example.com"

    # ── social media (label, icon_name, url) ──────────────────────────── #
    "social": [
        ("Twitter / X", "twitter",   "https://x.com/MohsinIqbal3007"),
        ("YouTube",     "youtube",   "https://www.youtube.com/@ScriptedByMohsin"),
        ("Instagram",   "instagram", "https://www.instagram.com/scripted_by_mohsin/"),
        ("GitHub",      "github",    "https://github.com/Mohsiniqbalsumra"),
        ("LinkedIn",    "linkedin",  "https://www.linkedin.com/in/muhammad-mohsin-a4671a29a/"),                       # empty → hidden
        ("Discord",     "discord",   "https://discord.com/channels/@me/1279831371883352084"),                       # empty → hidden
        ("Website",     "globe",     ""),                       # empty → hidden
        ("Email",       "mail",      "mailto:Mohsiniqbalsumra@gmail.com"),
    ],
}
