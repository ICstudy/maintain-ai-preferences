# Maintain AI Preferences

**Remember why a decision was made, and when to make a different one.**

v0.1.0 · Local starter kit · [中文说明](README.md)

**[Download the full kit (ZIP)](https://github.com/ICstudy/maintain-ai-preferences/releases/download/v0.1.0/Maintain-AI-Preferences-v0.1.0.zip)** · [Skill, blank library and checksums](https://github.com/ICstudy/maintain-ai-preferences/releases/tag/v0.1.0) · [MIT license](LICENSE)

Keep project decisions, confirmed preferences and corrections in plain Markdown. The templates, optional offline editor and skill are written in Chinese. You can write your notes in any language. No server, plugin or account is needed to use the files.

## Quick start

1. Unzip the kit. Copy the [AI-Memory](AI-Memory/Start.md) directory into **your own private documents**, outside the distribution. Do not overwrite an existing directory. You can put the copy inside an existing Obsidian vault. A plain text editor also works.
2. Create a Markdown note in `Projects/`. Give it a descriptive name. Write down the chosen version, the parts to keep, what changed, what the evidence actually shows, and what to do next. A note can be as short as the example below.
3. Attach that single note to a fresh conversation, or authorize a compatible assistant to read only the relevant files. Ask it to continue the project. Try changing one condition. Does its advice change for the right reason?

> The venue lost network access, so we used paper check-in. The remote registration link served a separate group and remained in use. At the next venue, test whether a scan can actually be submitted and retrieved before choosing the check-in method.

## A one-time prompt

Copy only the parts you need. Existing personalization settings can stay untouched.

~~~text
Review this project using the information I provided. Write a short Markdown handoff with the chosen version, the parts to preserve, the reason for the decision, evidence and remaining uncertainty. Explain what would change your next recommendation. Do not turn a one-off choice into a lasting preference. Return a draft only. Do not save anything.
~~~

## Optional tools

- Open [Start.html](Start.html) locally in a browser. The first tab creates Markdown notes. The second combines up to eight selected files for review. Downloads go through the browser. Move the files into your own library. Reloading clears the page's working draft.
- Install the entire [skill directory](skills/maintain-ai-preferences/SKILL.md) through a compatible client, keeping its references. Avoid a second copy of the same skill. Specify your allowed directory separately. If it does not activate automatically, invoke `$maintain-ai-preferences` where supported or attach the skill text and your selected notes.
- Keep `Review-Later/` outside everyday access. Never treat tentative observations as confirmed facts. Update the original note when the user corrects a decision. Do not grant an assistant access to an entire unrelated vault.
- Turn off access in your client when you no longer want it to read the files. Revoking access does not remove copies you have already shared.

This release does not train a model, harvest chat logs, host an MCP service, modify personalized instructions, or synchronize devices. Local storage does not prevent a cloud AI from processing material that you send to it.
