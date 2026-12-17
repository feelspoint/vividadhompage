---
title: Building AD Safari: How to Make a Photo Gallery Site Light and Fast
description: How we built AD Safari, our photo and video gallery: room structure, WebP images, removing location data, short films and serverless deployment.
seo_title: Building AD Safari: A Light, Fast Photo Gallery
tags: AD Safari, photo gallery, WebP, image optimization, web development
---
[AD Safari](https://ad-safari.co.kr/) is an online photo and video gallery that VIVIDAD builds and runs itself. Under the title "Light & Distance," it shows photographs and short films taken in Jeju and across Korea from 2016 to 2026, divided into seven rooms. This post covers the principles we set to make a photo-centered site light and fast.

![A highland path in Jeju](mountain-007 "A photograph hanging in AD Safari's Mountain room. Yeongsil Trail, Hallasan, Jeju")

## Concept: an exhibition, not a website

From the start, AD Safari was planned not as "a website with many photos" but as "an online exhibition." So its structure follows a museum.

- **Entrance**: The title, a featured film, a short introduction to the exhibition and a guide to the rooms.
- **Rooms**: Seven rooms, Mountain, Sea, Forest & Water, Sky, Heritage, City and Table, each on its own page.
- **Labels**: Every work has a label with its number, title, place and year, and medium (photograph or film).
- **Viewing**: Tap a work to see it full screen, and at the end of each room there is a way to the previous and next rooms.

The design uses generous whitespace and a calm tone with no slanted type. The goal was to keep everything else on the screen as quiet as possible so the photographs are the main character.

![The sky seen from under the eaves](heritage-001 "A scene from the Heritage room")

## Photos as WebP in two sizes

An original photo can be several MB. Uploaded as-is, opening one room would take tens of MB. So a conversion script turns every photo into WebP files in two sizes.

| File | Size | Use |
|---|---|---|
| Large image | Up to 2000px on the long side | Full-screen viewing |
| Small image | Up to 900px on the long side | Room listings |

We use `srcset` so the browser picks the file that fits the screen, and photos not yet on screen load later (`loading="lazy"`). Photos smaller than the target are never upscaled.

## Always remove location data

Photos taken with a smartphone contain EXIF data, including the shooting location (GPS). Even among landscape shots, photos taken near home or a hotel can slip in, so the conversion removes all EXIF. If the orientation data disappears with it, portrait photos show up sideways, so the script rotates them upright before saving.

> The original files are never modified; the conversion script always works on copies. Originals are not uploaded to the repository and are stored separately.

## Short films: silent and under 3 MB

Films play silently on a loop, like video works in an exhibition hall. To keep file sizes small, we set these rules.

- MP4 with the H.264 codec, no audio track
- About 3 MB or less per film
- Higher compression for scenes with a lot of motion, such as petals or leaves
- A separate poster image for the first frame, so there is no blank screen before the film loads

## Pages are built by a script

The list of works is kept as data inside a single Python script. To add a new work, convert the photo, add the title, place and year to the list, and run the script. Along with each room page, the script automatically creates:

- A sitemap including photo and video information
- Structured data with image and video information for each work
- A summary file for AI search (llms.txt)
- Link preview images for each room

The fewer files people manage by hand, the fewer mistakes there are.

## Serverless deployment

AD Safari is deployed on Cloudflare Workers. Static files are delivered quickly from a global network, and the few rules we need are handled with a little code.

- `http://` requests and the `www` address go to the canonical address (`https://ad-safari.co.kr`) in a single redirect
- Addresses ending in `.html` go to the address without the extension
- Changes merged into the main branch deploy automatically

The key was handling redirects in one step so search engines see only one canonical address.

![Sunset in Jeju](sky-005 "A scene from the Sky room. Hallim, Jeju")

## Wrapping up

In the end, the quality of a photo-centered site comes down to how lightly and quietly it shows the photographs. Images at the right size, location data removed, short and light films, and pages and search information generated automatically. We applied the same principles to the vividad.net blog.

All of AD Safari's works can be seen at [ad-safari.co.kr](https://ad-safari.co.kr/). If you need a similar site, [get in touch](/en/contact/).
