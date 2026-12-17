---
title: SEO Basics for Content Sites: What Makes a Page Search Engines Like
description: The on-page SEO we applied to our content site: titles, URL structure, internal links, image optimization, page speed and author information.
seo_title: SEO Basics for Content Sites
tags: SEO, search optimization, on-page SEO, Core Web Vitals, internal links
---
Search engine optimization (SEO) is easy to think of as a technique for stuffing in keywords. But today's search engines look less at keyword counts and more at whether the page actually helps the person who searched. So good SEO overlaps mostly with making good pages.

vividad.net started as a one-page photo gallery. Then we rebuilt it as a content site with a company introduction, services and blog posts. This post sums up the on-page SEO we applied along the way.

## 1. One topic per page

Search engines evaluate content page by page. Mix several topics on one page and it becomes unclear what the page is about.

- Narrow each post so it answers one question.
- If you have several posts on the same topic, merge them or split them by perspective.
- Reduce pages with almost no content (empty categories, pages with only photos), or add explanation to them.

> Many thin pages can get the whole site judged as "low value." It is also a typical reason for being rejected in AdSense review for "low value content."

## 2. Titles, descriptions and headings

- **title**: The line shown largest in search results. Make it different for each page and put the key words first.
- **meta description**: May be used as the summary in search results. Make people want to click, without exaggerating.
- **h1 and h2**: Use only one page title (h1) and divide the content with h2 and h3 headings. Ideally, reading just the headings shows the flow of the post.

## 3. Readable URLs and site structure

Keep URLs short and meaningful. vividad.net uses the form `/category/post-address/`. This post, for example, is at `/en/dev/content-seo-basics/`.

Dividing content into categories helps both people and search engines understand the site's structure. At the top of each page we show the navigation path (Home › Dev Notes › post title), and give the same information as BreadcrumbList structured data.

## 4. Internal links

Search robots find pages by following links. A page that no other page links to may be treated as less important, even if it is in the sitemap.

- Link naturally from the body of a post to related posts or service pages.
- Show related posts from the same category under each post.
- Write link text that describes the destination, such as "our services," rather than "here."

## 5. Image optimization

On a site with many photos, images determine both speed and search visibility.

| Item | What we did |
|---|---|
| File format | Converted to WebP to reduce file size |
| Size | Made large and small versions and load the right one for the screen with `srcset` |
| Lazy loading | Photos outside the first screen load later with `loading="lazy"` |
| Layout | Set `width` and `height` so the page doesn't jump when photos load late |
| Alt text | Describe what each photo shows with `alt` |
| Privacy | Removed EXIF data such as shooting location before uploading |

## 6. Page speed and Core Web Vitals

Google uses metrics called Core Web Vitals to measure the speed and stability that real users experience.

- **LCP**: How long until the largest piece of content appears on screen
- **INP**: How long until the screen responds to a click or input
- **CLS**: How much elements on the screen shift while loading

Sites built as static HTML don't need a server to build each page on every request, which gives them an advantage on these metrics. Cutting heavy scripts and loading only the large first-screen photo first already improves things a lot. You can check them in Search Console's Core Web Vitals report and in PageSpeed Insights.

## 7. Show who wrote it

In its search quality guidelines, Google puts weight on Experience, Expertise, Authoritativeness and Trust, often called E-E-A-T. It isn't a score that gets calculated, but it is a good summary of what makes a page trustworthy.

- Have an about page, a way to get in touch, and a privacy policy.
- Show the author, the publication date and the update date on every post.
- Include content that shows experience, such as photos you took and mistakes you made and learned from.

## 8. The mobile screen

Search engines evaluate pages based on the mobile version (mobile-first indexing). Make sure nothing appears only on desktop, and check on a real phone that text sizes and button spacing are easy to use with a finger.

## Wrapping up

SEO isn't something you set once and forget; it is steadily building up good posts and keeping the structure tidy. Search registration and sitemap submission are covered in the [search registration checklist](/en/dev/search-and-ai-search-setup/), and AI search readiness in the [GEO post](/en/dev/geo-generative-engine-optimization/).

VIVIDAD applies these SEO basics from the start when building websites. See [our services](/en/services/#development) for details.
