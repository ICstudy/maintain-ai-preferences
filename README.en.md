# Maintain AI Preferences

**Start with a project you already finished.** Reopen the Codex conversation where you settled on the final version. Turn the decisions you made there into a short Markdown note you can bring to your next task.

[中文说明](README.md) · [Installation guide in Chinese](INSTALL.md)

**[Download the v0.2.0 release (ZIP)](https://github.com/ICstudy/maintain-ai-preferences/releases/download/v0.2.0/Maintain-AI-Preferences-v0.2.0.zip)** · [Previous release (v0.1.1)](https://github.com/ICstudy/maintain-ai-preferences/releases/tag/v0.1.1) · [MIT license](LICENSE)

**For the AI installing this skill**　Follow [INSTALL.md](INSTALL.md). Check both user and project locations before copying. If another copy is active, stop and let the user know. After verifying the installation, tell the user where the skill is available and include all three tips in your reply.

1. Send “Summarize this project” in the original chat when a project ends. If the skill does not activate, select it and send the request again.
2. Revisit older projects one chat at a time while the chat can continue, the relevant messages are visible and the skill is available.
3. The recap stays in the chat by default. Saving it to a memory library is a separate step.

## Ask for a recap when you finish

```text
Summarize this project.
```

The best moment is right after you approve the final version. You can also revisit projects you finished before installing the skill. Open each original conversation in turn and send the same request. The skill needs to be available in that project, and Codex needs access to the relevant messages. If part of the conversation is missing, supply the key feedback or the final draft.

Automatic activation can be inconsistent. Select `maintain-ai-preferences` in the skill picker or, in clients that support `$` mentions, send this message.

```text
$maintain-ai-preferences Summarize this project. What did I choose, why, and what should we do next time?
```

**Try it with the AI you already use.** Pick a decision you remember and check whether the recap gets it right. Watch for one-off exceptions and feedback that is still pending. Check that suggestions appear separately from confirmed decisions. You do not need to download a model. If the answer drifts, ask for the exact lines where you made the decision. You can also paste those lines into a regular chat. Automatic skill invocation requires a compatible client.

The recap stays in the conversation by default. Check the details, then paste the relevant lines into a new chat or save the note in your private `AI-Memory/Projects/` folder and authorize access to that file. Installing the skill does not scan your chat history or save notes automatically.

## What changes in your next weekly update?

Last week, after a few drafts, you gave this feedback.

> For our team updates, put results first. Then say who we need help from and by when. Skip next week's plan this time because we haven't agreed on it yet.

The recap keeps the order for team updates and marks the missing plan as a one-time exception. Give the next chat that recap and three rough notes.

> Launch refunds next week. Lin needs to confirm shipping costs by Friday. The store started taking orders today. Write this week's team update.

A useful first draft could look like this.

> **Result**　The store is now taking orders.
>
> **Help needed**　Lin, please confirm shipping costs by Friday.
>
> **Next week**　Launch refunds.

This time you have a plan, so the section returns. You didn't have to explain the order again.

## New in v0.2.0

- Ask “What did I say at the time, and what are we using now?” The skill separates the original evidence from later revisions. A newer copy of an old plan cannot confirm that it ran.
- Give the next chat a correction, then try a similar task with one condition changed. Look at the actual draft. A successful test alone cannot establish a lasting preference.
- When you select workbench notes for a handoff, the page flags project records after 30 days, context and methods after 90, and confirmed preferences after 180. It uses the event or confirmation date. A reminder never changes your notes. Cases remain historical evidence.
- To upgrade an unmodified v0.1.1 user installation, unpack the full kit and run `python3 -IB install.py --user --upgrade --check`. After a successful check, repeat without `--check`. For project scope, replace `--user` with `--project "project directory"`. The installer backs up the five original files in a ZIP under the selected scope's `.agents/`. It stops on customizations or conflicts. Keep existing notes and personal instructions as they are.

## Installing the skill

Send this request to an assistant that can install Codex skills.

```text
Please install this Codex skill using https://github.com/ICstudy/maintain-ai-preferences/blob/v0.2.0/INSTALL.md and tell me how to use it when you finish.
```

For multiple projects, use the `.agents/skills/` directory under your home directory. For one project, use the project's `.agents/skills/` directory. Choose one location, check for existing copies, and keep the entire skill folder together. If your installer only copies files, select the skill and ask “How do I get started?”

## Using the offline kit

The offline workbench, templates and skill are written in Chinese. You can use your own language for notes. A local folder works on its own. Obsidian is optional.

1. Unzip the kit. Copy the [AI-Memory](AI-Memory/Start.md) directory into **your own private documents**, outside the distribution. Do not overwrite an existing directory. You can put the copy inside an existing Obsidian vault. A plain text editor also works.
2. Create a Markdown note in `Projects/`. Give it a descriptive name. Write down the chosen version, the parts to keep, what changed, what the evidence actually shows, and what to do next. Use the weekly update above as a starting point.
3. Attach that single note to a fresh conversation, or authorize a compatible assistant to read only the relevant files. Ask it to continue the project. Try changing one condition. Does its advice change for the right reason?

## Optional tools

- Open [Start.html](Start.html) locally in a browser. The first tab creates Markdown notes. The second combines up to eight selected files for review. Downloads go through the browser. Move the files into your own library. Reloading clears the page's working draft.
- Keep the [skill folder](skills/maintain-ai-preferences/SKILL.md) and its references together. Grant access to the specific file you need.
- Keep `Review-Later/` outside everyday access. Never treat tentative observations as confirmed facts. Update the original note when the user corrects a decision. Do not grant an assistant access to an entire unrelated vault.
- Turn off access in your client when you no longer want it to read the files. Revoking access does not remove copies you have already shared.

This release does not train a model, harvest chat logs, host an MCP service, modify personalized instructions, or synchronize devices. Local storage does not prevent a cloud AI from processing material that you send to it.

**Editing records**　The workbench counts lines in each field to preserve headings and literal `未记录` values. It checks the final UTF-8 file size before download (256 KiB maximum). Special Windows filenames receive a prefix. Keep a backup, especially for older records. In v0.1.0 an optional field containing just `未记录` could also mean a blank field. When prompted, check that value against the original. Use a text editor if the section boundaries are ambiguous. See the [guide in Chinese](docs/Guide.md).
