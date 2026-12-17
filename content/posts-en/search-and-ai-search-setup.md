---
title: From Google and Naver Registration to AI Search: A Checklist for a New Site
description: Search Console and Naver Search Advisor registration, sitemaps, structured data, indexing reports and llms.txt for a new site.
seo_title: New Site Checklist: Google, Naver and AI Search
tags: SEO, GEO, Search Console, Naver Search Advisor, sitemap, llms.txt
---
Building a site doesn't mean it shows up in search right away. Search engines have to know the site exists, crawl its pages and understand their content before it appears in results. Recently, AI search such as ChatGPT and Perplexity also reads sites and cites them in answers more and more often.

This post is the checklist we put together while registering vividad.net with search engines and AI search.

## 1. The basics: pages search engines can read well

Before registering, get the pages themselves in order.

- **Title and description**: Write a different `<title>` and meta description for each page. Naver Search Advisor recommends titles within 40 characters and descriptions within 80 (Korean characters), so put the key point first.
- **Canonical URL**: If the same page opens at several addresses, tell search engines the representative one with `canonical`.
- **Image alt text**: Describe what each photo shows with `alt`.
- **Link previews**: Set Open Graph tags and a 1200×630 representative image to tidy up how shared links look in messengers and social media.

## 2. Structured data (JSON-LD)

Structured data describes a page's content in a format search engines understand easily. Using Schema.org, you can mark up company information (Organization), the website (WebSite), posts (BlogPosting), frequently asked questions (FAQPage) and navigation paths (BreadcrumbList).

Adding structured data won't raise your ranking overnight, but it helps search engines and AI understand exactly whose site this is and who wrote each post, and when. After writing it, check for errors with Google's Rich Results Test.

## 3. robots.txt and the sitemap

`robots.txt` is a file at the root of the site that tells search robots what they may crawl. On the last line, put the address of your sitemap.

The sitemap (`sitemap.xml`) is the list of pages on the site. It has to be updated with every new post, so it is convenient to generate it automatically during the build.

> AI search robots (for example OAI-SearchBot, Claude-SearchBot and PerplexityBot) also follow robots.txt. Which robots to allow depends on your site's policy. For a site like a company introduction, which benefits from being widely known, allowing them is usually the better choice.

## 4. Registering with Google Search Console

1. Add a property in Search Console and verify ownership by uploading an HTML file or adding a DNS record.
2. Submit your sitemap address (`sitemap.xml`) in the Sitemaps menu.
3. For important new pages, use URL Inspection and click "Request indexing."

## 5. Registering with Naver Search Advisor

Naver, Korea's largest search portal, works similarly. Register the site, upload the HTML verification file to the site root to prove ownership, then submit the sitemap from the request menu.

One mistake we made: the sitemap field was prefilled with the site address, we submitted it as-is, and got a "the format is not valid" error. You need to enter the full address including `sitemap.xml`. After registering, using "web page collection" requests for main pages speeds up crawling.

## 6. Reading the indexing report

Search Console's page indexing report lists pages that are "not indexed." The numbers look worrying, but most are normal.

| Reason | Meaning | Action |
|---|---|---|
| Page with redirect | Addresses such as www, http or old URLs that move to the canonical address | Leave it if the redirect is intended |
| Alternate page with proper canonical tag | Another address pointing to the canonical URL | Normal |
| Discovered - currently not indexed | Found but not crawled yet | For new pages, wait or request indexing |
| Crawled - currently not indexed | Crawled, but judged low in value for indexing | Improve the content |

What matters is that your canonical addresses are under "Indexed." Clicking "Validate fix" again on redirect pages gives the same result, so you don't need to worry about them.

## 7. llms.txt for AI search

llms.txt is a Markdown file that summarizes a site's key information and links to its main pages so AI can understand the site quickly. Not every AI service officially uses it as a standard yet, but it costs little to make and lets you gather information that must be conveyed accurately, such as company details, in one place. vividad.net generates an llms.txt with its post list automatically at build time.

In the end, the pages AI search likes to cite are pages that are good for people to read too: sentences that answer the question directly, clear headings, accurate facts, and writing that makes clear who wrote it.

## Wrapping up

Search registration is not a one-time job but a cycle of preparing, registering, checking reports and improving. With the basics, structured data and a sitemap in place, registration with Search Console and Search Advisor, and a habit of checking the reports regularly, you are covered.

When VIVIDAD builds websites, we set up search registration and AI search readiness as well. See [our services](/en/services/#development) for details.
