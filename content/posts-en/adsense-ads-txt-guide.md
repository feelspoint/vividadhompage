---
title: Setting Up AdSense ads.txt and app-ads.txt, and the Status Messages You'll Often See
description: How to set up ads.txt and app-ads.txt for AdSense and AdMob, and what "Not found" and "Low value content" mean, from our own experience.
seo_title: AdSense ads.txt and app-ads.txt Setup Guide
tags: AdSense, ads.txt, app-ads.txt, AdMob, website monetization
---
To show Google AdSense ads on a website, you go through site ownership verification, ads.txt setup and a site review. The setup itself isn't hard, but status messages don't update right away and the reasons are often brief, so it is easy to get confused. Here is what we learned applying with several sites.

## What is ads.txt?

ads.txt (Authorized Digital Sellers) is a text file that publicly states "only these companies may sell ad space on this site." Ad buyers check this file to confirm they are dealing with an authorized seller. If you use AdSense, your publisher ID must be in this file.

### File format

The content is one line, made of four fields separated by commas.

> google.com, pub-0000000000000000, DIRECT, f08c47fec0942fa0

| Field | Meaning |
|---|---|
| google.com | The ad system's domain |
| pub-… | Your AdSense publisher ID |
| DIRECT | You have a direct contract |
| f08c47fec0942fa0 | Google's certification authority ID (the same for every AdSense user) |

### Where to put it

The file must be at the root of the domain. Opening `https://your-domain/ads.txt` should show its content directly. It won't be recognized in a subfolder. On a static site, just create an `ads.txt` file at the root of the repository.

### Clean up if you changed accounts

If you used a different AdSense account before, a line with the old publisher ID may still be in the file. Remove lines for accounts you no longer use and keep only the current one. Remove old ad code left on your pages as well.

## app-ads.txt: if you use app ads (AdMob)

For AdMob ads in a mobile app, you use app-ads.txt. The format is the same as ads.txt, and with the same publisher ID the content is the same too. The difference is location: it must be at the root of the **developer website** registered in the app store for AdMob to find it. So make sure the developer website in your store listing matches the domain where app-ads.txt lives.

## Status messages you'll often see

### ads.txt "Not found"

You often see "Not found" even after uploading the file. Usually it is because AdSense hasn't checked the file again yet. The check cycle is long and can take several days. Check the following first, and if nothing is wrong, wait.

- Does `https://your-domain/ads.txt` open directly in a browser?
- Do the `www` address and the `http://` address lead to the same file?
- Is the file served as plain text (text/plain)?

### "Low value content" or "Screens without publisher content"

These are the most common reasons for failing the site review. They are not a technical setup problem but a matter of the amount and quality of content. Our own company homepage was a one-page site with only a photo gallery and a short company introduction at first, and it failed the review for this reason.

If you get this message, review the site before applying again.

1. **Is there enough to read?** You need several pages with writing of your own, not pages with only photos or links.
2. **Is the site structure clear?** Visitors should easily reach the main pages from the menu.
3. **Are the basic pages there?** A company or operator introduction, contact information and a privacy policy.
4. **No ad code on empty screens**: Don't put ad code on redirect pages, 404 pages or "coming soon" pages.

Prompted by this review, vividad.net separated its about, services, contact and privacy pages, and was rebuilt as a blog-style site with insights, dev notes, travel and food. The post you are reading is part of the result.

## What to include in your privacy policy

Sites using AdSense must disclose the use of third-party advertising cookies in their privacy policy. State that third-party vendors, including Google, use cookies to serve ads based on visit history, and how users can opt out of personalized ads (with a link to the ad settings page).

## Wrapping up

ads.txt is a simple job that is done once the format and location are right, and most status messages update if you wait. The part that really takes time is the site review. In the end, the surest preparation is content worth reading and a clear site structure.

When VIVIDAD builds websites and apps, we also take care of ad integrations such as AdSense and AdMob and policy compliance. Send any questions through the [contact page](/en/contact/).
