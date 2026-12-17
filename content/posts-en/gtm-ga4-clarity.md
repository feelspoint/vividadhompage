---
title: Managing GA4 and Clarity with One Google Tag Manager Container
description: How we moved GA4 and Microsoft Clarity into Google Tag Manager: the order of the move, the setup, and how to avoid double counting.
seo_title: Managing GA4 and Clarity with Google Tag Manager
tags: GTM, Google Tag Manager, GA4, Clarity, web analytics
---
As you run a website, analytics tools and ad tags keep piling up. If you put Google Analytics 4 (GA4) for visitor statistics, Microsoft Clarity for click and scroll behavior, and ad conversion tags all directly into the page code, management gets harder and harder.

We too first put GA4 and Clarity code directly into every page, then moved them to Google Tag Manager (GTM). This post records how.

## Why use a tag manager

With GTM, you put a single container snippet on your pages and add and manage every other tag in the GTM web interface.

- **Add tags without changing code**: You don't need to redeploy the site to add a new analytics tool or ad tag.
- **Manage in one place**: You can see on one screen which tags run on which pages.
- **Preview and versions**: You check changes in preview mode before publishing, and roll back to a previous version if something goes wrong.

## The order of the move

Get the order wrong and the same visit is counted twice, or there is a gap with no measurement. This is the order we followed.

1. **Clean up the old code**: Remove the GA4 and Clarity code placed directly on the pages.
2. **Install GTM**: Put the container snippet from GTM at the very top of the `<head>` on every page and deploy.
3. **Add the GA4 tag**: Create a new Google tag in GTM and enter the GA4 measurement ID. Set the trigger to all pages (Initialization or All Pages).
4. **Connect Clarity**: In the installation menu of your Clarity project settings, choose the Google Tag Manager integration and Clarity adds its tag to your GTM container.
5. **Check in preview**: Open the site in GTM preview mode and confirm that each tag fires exactly once.
6. **Publish**: When everything checks out, publish the container. Until you publish, real visitors aren't affected.

> Put steps 1 and 2 in the same deployment. If you remove the old code first and add GTM later, visits in between are not measured.

## Avoiding double counting

The most common mistake is the same measurement code running twice. If you leave the GA4 code on the page and also add a GA4 tag in GTM, every page view is recorded twice. If page views double while visits stay the same, suspect duplication.

- Search the page source for any place where the measurement ID (starting with `G-`) is written directly.
- Check that there aren't two or more tags in GTM using the same measurement ID.
- In GA4's real-time report, check that one visit records `page_view` only once.

## Rules we settled on

Running several sites, we arrived at a few rules.

| Rule | Why |
|---|---|
| A separate container for each site | Tags and triggers don't get mixed up, and permissions are easier to manage |
| Name tags with both the tool and the site | For example, "GA4 - vividad.net," so you can tell at a glance later |
| Only the GTM snippet on the page | All analytics and ad tags are managed in GTM |
| Write a short note when publishing | You can quickly find the version that caused a problem |

Code that verification tools must read directly from the page source, such as an ad platform's site ownership code (for example, the AdSense meta tag), is the exception and stays on the page.

## Update the privacy policy too

GA4 and Clarity use cookies to collect visit information. When you add or change tools, your privacy policy should say which tools you use and why. We updated the list of external services in our policy when we moved the tags.

## Wrapping up

A tag manager takes a little effort to set up, but once organized, managing tags becomes much easier. Three things matter: deploy the removal of old code and the GTM install together, never let the same measurement ID run twice, and always check in preview before publishing.

When VIVIDAD builds websites and apps, we design the analytics and ad integrations along with them. See [our services](/en/services/#development) for details.
