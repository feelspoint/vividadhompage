---
title: GEO (Generative Engine Optimization): Making a Site AI Answers Cite
description: The basics of GEO: help AI search such as ChatGPT, Perplexity and Google AI Overviews understand and cite your site accurately.
seo_title: GEO: How to Get Your Site Cited in AI Answers
tags: GEO, AI search, generative engine optimization, llms.txt, structured data, SEO
---
Search used to return a list of links, and people clicked through to find the answer. Now, more and more often, AI such as ChatGPT, Perplexity and Google's AI Overviews reads several pages and shows a summarized answer. The sites cited as sources next to that answer are the new "search visibility."

GEO (Generative Engine Optimization) is the work of helping AI understand a site's content accurately and cite it in its answers. This post sums up the GEO measures we applied to vividad.net.

## How GEO differs from SEO

| | SEO | GEO |
|---|---|---|
| Goal | Rank high in the list of search results | Be cited as a source in AI answers |
| Who reads | Search robots and people | Search robots and AI models |
| What matters | Topic relevance, links, speed | Accurate facts, clear sentences, trustworthy sources |

They are not separate jobs. Most AI search builds its answers from pages collected by search engines, so a site with solid SEO basics also has an edge in GEO. GEO is closer to checking once more, on top of that, whether AI can cite you without misunderstanding.

## 1. Let AI search robots in

AI services collect pages with their own robots, such as OpenAI's OAI-SearchBot, Anthropic's Claude-SearchBot and Perplexity's PerplexityBot. These robots follow `robots.txt` too, so blocking them also reduces your chances of being cited.

For a site like a company introduction, which benefits from being widely known, allowing them is usually better. If there are areas you don't want to expose, block only those paths.

> Important content is safer in the HTML itself than shown only after JavaScript runs, because not every robot runs JavaScript. vividad.net is built as static HTML, so every post is in the HTML as is.

## 2. Sentences that answer the question directly

AI finds the answer to a question in a page and summarizes it. So posts with a clear question and answer are cited more easily than posts where the answer is buried deep in a paragraph.

- Write headings as a question or a key topic. For example: "Where should ads.txt go?"
- Put the conclusion in the first sentence right under the heading.
- Write verifiable facts, such as numbers, dates and names, accurately.
- Put comparisons in tables and steps in numbered lists.

## 3. Frequently asked questions (FAQ)

An FAQ pairs questions with answers, a format AI can use well. On vividad.net's [services page](/en/services/) we collected the questions we really get often as an FAQ, and marked up the same content as FAQPage structured data.

## 4. Make "who" and "what" clear with structured data

A common way AI cites incorrectly is by mixing up basic information such as company name, services and contact details. Write this information clearly with Schema.org structured data (JSON-LD).

- **Organization**: company name, logo, address, services it runs
- **WebSite**: site name and main address
- **BlogPosting**: post title, author, publication and update dates
- **FAQPage**, **BreadcrumbList**: questions and answers, position of the page

Use the same company name throughout the site. vividad.net writes the English and Korean names together, as in "VIVIDAD (비비다드)," so the company is understood as the same one whichever name people ask about.

## 5. llms.txt

llms.txt is a Markdown file at the site root that summarizes the site's key information and main pages. Not every AI service officially uses it as a standard yet, but it costs little to make and gathers company information accurately in one place.

vividad.net's llms.txt contains the company introduction, services, sites we run, and the list of posts. When we write a new post, it is updated automatically during the build.

## 6. Show dates and sources

AI uses dates to tell old information from new.

- Show the publication and update dates on every post, and update the date when you change the content.
- When citing outside material, name the source.
- Results of things you actually did (settings screens, errors you hit, real numbers) can't be found elsewhere, which makes them valuable to cite.

## 7. How to check

GEO doesn't yet have well-organized reports like SEO does, so the habit of checking for yourself matters.

1. Ask AI search services about your company name or the topics of your posts, and check the answers and their sources.
2. If wrong information comes up, make the relevant content on your site clearer.
3. In your analytics tool, look separately at visits coming from AI services (referral sites).

## Wrapping up

The heart of GEO is not a trick to fool AI but organizing your site's content so it is accurate and easy to read. Sentences that answer questions directly, consistent company information, structured data, and dates and sources make a site good for both people and AI.

SEO basics are in [SEO Basics for Content Sites](/en/dev/content-seo-basics/), and search engine registration in the [search registration checklist](/en/dev/search-and-ai-search-setup/). See VIVIDAD's web development services on [our services page](/en/services/#development).
