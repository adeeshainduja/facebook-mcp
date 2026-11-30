# MALI CREATION — Creative AI Advertising Campaign Guidelines

These rules guide every Mali Creation campaign, including scheduled marketing previews. Use them together with [brand.md](brand.md), which is the source of truth for the company details, colors, logo, and contact information.

## Campaign goal

Create customer-focused Facebook advertising for Mali Creation's signmaking, interior branding, and business branding services. Every campaign should address one real customer problem or aspiration and explain the value of a relevant service without promising unverified sales or results.

## Verified company information

- Business: MALI CREATION
- Location: Nugegoda, Sri Lanka
- WhatsApp: 072 635 8976
- Logo: `assets/logo.png`
- Slogan: **MALI CREATION — ඔබේ Business එකට කැපී පෙනෙන අලුත් පෙනුමක්!**
- Services: LED light boards; 3D embossed boards; acrylic sign boards and lettering; illuminated shop signs; shop name boards; interior branding; custom business signage; business branding.
- Brand colors: plum `#7A1F5D`, gold `#F4C95D`, and white `#FFFFFF`; use the existing logo on a suitable light field.

Do not invent prices, discounts, guarantees, completed projects, testimonials, customer names, addresses, or contact details. Treat generated scenes as design concepts, not evidence of installed work. Label a realistic mockup as a design concept when viewers might mistake it for a completed project.

## Pre-campaign review

Before creating a campaign:

1. Read `brand.md` and this guide.
2. Review recent Facebook Page posts using the connected MCP when available.
3. Review local SQLite campaign history without changing or deleting it. Treat generated, dry-run, failed, scheduled, publishing, uncertain, and published states accurately; a dry run is never proof of publication.
4. Choose a primary customer, problem, service, headline, and visual concept that differ from recent campaigns.
5. Make one preview image for the daily campaign. Do not repeatedly regenerate without the owner's review.

Potential audiences include retail shops, restaurants, cafes, clothing stores, salons, fitness centers, hotels, supermarkets, offices, showrooms, pharmacies, education providers, entrepreneurs, and new business owners. Problems may include poor visibility, dated signage, weak first impressions, poor nighttime visibility, an unfinished interior identity, a new opening, or difficulty standing apart from nearby businesses. Rotate audiences and services; do not default to storefronts or repeat the same problem and composition.

## Creative direction

- Use the native AI image generation tool for original artwork. Do not substitute a Pillow template or the MCP's legacy square templates for the campaign artwork.
- Prefer a Facebook feed portrait at **4:5, 1080 × 1350 pixels**.
- Build one memorable, legible visual idea. Consider surreal product photography, oversized scale, miniature environments, architectural visualization, optical illusions, before-and-after storytelling, crafted material textures, or other editorial concepts.
- Adapt the visual storytelling, lighting, hierarchy, and composition of `references/automore/` without copying AUTOMORE branding, logos, automotive content, wording, phone numbers, or an existing composition.
- Avoid generic AI storefront images, repeated layouts, random decoration, excessive gradients, fake writing, fake logos, and inaccurate Sinhala.
- Use the existing `assets/logo.png`. If generated text is unreliable, leave clean space and add precise local text/logo overlays while keeping the AI artwork as the main visual.
- Keep the headline short, high contrast, and readable on a phone. Include a concise supporting message, WhatsApp number, and clear CTA in the design when layout permits. Use verified colors intelligently, not mechanically.
- Check every visible word, Sinhala glyph, number, logo, and crop at final size. If text cannot be verified, remove it or stop and report the issue.

## Caption style

Write like a creative Sri Lankan advertising agency speaking directly to a local business owner. Use natural, conversational Sinhala with familiar English words such as shop, café, salon, sign board, design, and WhatsApp where they sound natural. Do not translate an English marketing pitch word for word. Aim for **150–250 words where the campaign supports it**, using short, persuasive paragraphs of one to three sentences; never pad the copy to meet a count.

Every caption must:

1. Start with a **powerful, memorable question or headline** tied to this customer's situation. It should make sense before the reader sees the service list. Vary question hooks, short statements, relatable moments, and aspirations instead of beginning every caption the same way.
2. Name a genuine business need or problem so the intended customer recognizes their situation.
3. Explain in simple, emotionally engaging language how Mali Creation can help and what the customer gains: a shop name that is easier to notice after dark, a clearer entrance sign, or a more welcoming reception wall, for example. Choose benefits that fit the advertised service; do not promise sales, revenue, or guaranteed results.
4. List **4–6 services relevant to this campaign**, each with a ✅ checkmark emoji. Do not add unrelated services just to fill the list.
5. Give the reader a persuasive, easy next step on WhatsApp: send a shop photograph or preferred design so Mali Creation can discuss signage that suits the business. Connect the invitation to the need raised in the opening; avoid generic endings such as "Contact us for more details."
6. Always state **Nugegoda, Sri Lanka** and **WhatsApp: 072 635 8976**.
7. Include the verified slogan exactly: **MALI CREATION — ඔබේ Business එකට කැපී පෙනෙන අලුත් පෙනුමක්!**
8. Use attractive, relevant emojis naturally; avoid clutter.
9. Include **6–10 relevant hashtags**, including `#MaliCreation`.
10. Keep AI-generated mockup disclosures short and clear. For example: **AI design preview එකක් — නිම කළ වැඩක ඡායාරූපයක් නොවේ.** State it once; do not repeatedly use "concept" throughout the sales copy.

Use simple, emotionally engaging words that people actually say. Avoid formal Sinhala, complicated explanations, technical marketing jargon, robotic sentences, and short generic captions. Do not use **"අවකාශය"** or **"focal point"** in captions. Name the actual place instead: shop එක, café එක, reception එක, entrance එක, or බිත්තිය. Use "concept" only when necessary for the brief mockup disclosure. Avoid stock phrases about brand identity when a concrete benefit would be clearer.

Before finalizing, read the caption as if speaking to a local shop owner. Replace anything that sounds translated, abstract, repetitive, or like an assistant explaining a design. Check that it clearly communicates **a customer need, Mali Creation's solution, and a reason to contact the team**. The requirements above are a checklist, not a fixed paragraph template.

## Variety and history

Use recent posts and local campaign history to avoid repeating the campaign opening, customer problem, service focus, headline, visual metaphor, composition, and caption structure. Record campaign activity through existing MCP workflows when appropriate. Never erase history to make content appear new.

Change the customer problem, opening, and caption structure every day. Do not reuse the previous caption with different service names. If a draft would work unchanged for yesterday's image, rewrite it around today's customer situation and service benefit. Rotate the storytelling approach while retaining the verified contact details, slogan, relevant services, CTA, and hashtags.

## Safety and daily operation

- Daily automation may prepare copy, one artwork preview, dry-run campaigns, and reports. It must not change environment publishing gates.
- A dry-run confirms preview generation only. It does not mean Facebook published the post.
- Do not publish or schedule from a routine campaign task. Require explicit owner authorization for the specific publishing action and check `get_server_status` immediately before publishing; stop if `can_publish` is false.
- Never bypass duplicate protection, the one-successful-publication-per-Asia/Colombo-day limit, or concurrent-publishing reservations.
- Do not create paid advertisements or use Facebook Ads Manager.
- Do not expose credentials or place them in campaign copy, reports, prompts, or images.
- Save requested preview artwork in the project and report its actual path, caption, and validation results. Do not publish or schedule an initial preview.
