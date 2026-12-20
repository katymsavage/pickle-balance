# Pickle-Balance

Website for Pickle-Balance — strength and balance coaching for pickleball players who are new to athleticism. Hosted on GitHub Pages at [picklebalance.co](https://picklebalance.co).

## Structure

- `index.html` — single-page site (Story, About Katy, Method, Who It's For, Classes, Contact)
- `css/style.css` — styling
- `js/main.js` — nav toggle + contact form submission
- `CNAME` — custom domain config for GitHub Pages

## Contact form

The contact form posts to a Formspree endpoint set in the `action` attribute of `#contactForm` in `index.html`. To change where submissions go, update or reconnect the form at [formspree.io](https://formspree.io).

## Local preview

Just open `index.html` in a browser — no build step required.

## Short sign-up links

`picklebalance.co/feet`, `/feet-tue` (evening sessions), `/feet-thu` (morning sessions), `/duos`, `/duos2`, `/ddd`, `/mixed` and `/master` send people to the next session of that class. Each folder holds a tiny page that runs `js/go.js`, which looks the class up in `schedule/schedule.json` by its `key`. `/duos2` is the second Duos 'n Pros slot of the day.

The link goes straight to that date's OpenCourt page when `direct_links` in `scripts/schedule_config.json` has an entry for it, and to the class's general sign-up page when it doesn't. After adding new links, run `python3 scripts/build_schedule.py --links-only`.
