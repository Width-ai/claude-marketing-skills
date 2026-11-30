# Google Ads Guides | How the Google Ads Skills Work Together as One System

The Google Ads area has 10 skills. Each one works on its own, and installed side by side they form one system for running a Google Ads account with Claude:

1. **Account context** sets the ground rules: targets, approved claims, and what's off limits.
2. **Data pull** gets the numbers.
3. **Six skills** analyze the account or write new campaigns and ads, and propose changes.
4. **Apply changes** checks, previews, and applies the changes you approve.
5. **Change log** records every change with a review date.

Claude reads the account and proposes; you approve; then the changes go in.

---

## The system at a glance

```mermaid
flowchart TD
    A["Account context<br/>targets, claims, limits"] --> B["Data pull<br/>clean tables, metrics in code"]
    A --> C
    A --> D
    B --> C
    B --> D
    subgraph C["Build and write"]
        C1["Campaign builder"]
        C2["RSA asset writer"]
        C3["Headline optimizer"]
    end
    subgraph D["Review and clean up"]
        D1["Search terms to negatives"]
        D2["AI Max and PMax review"]
        D3["Recommendations triage"]
    end
    C --> E["Change set<br/>proposed changes"]
    D --> E
    E --> F["Apply changes<br/>check, preview, approve, apply"]
    F --> G["Change log<br/>reason and review date"]
    G -- "Review dates" --> B
```

---

## The skills

### Set up

| Skill | What it does | You get | Guide |
|---|---|---|---|
| google-ads-account-context | Interviews you once for the facts every other skill needs: target and break-even CPA or ROAS, what each conversion action really measures, approved offers and proof, protected terms, terms you don't want, competitor policy, and change limits. | `.agents/google-ads-context.md` | [Guide](google-ads-account-context.md) |

Start here. The other skills read this file first, and without it they ask for the same facts each time and write ads without any approved claims.

### Get the data

| Skill | What it does | You get | Guide |
|---|---|---|---|
| google-ads-data-pull | Pulls account data through a connector or reads CSV exports, cleans it into standard tables, and computes every metric and comparison in code. Answers questions such as "why did CPA go up this month?" | Clean CSVs in `google-ads-data/<end-date>/`, plus an answer split into facts, hypotheses, and missing data | [Guide](google-ads-data-pull.md) |

### Build and write

| Skill | What it does | You get | Guide |
|---|---|---|---|
| google-ads-campaign-builder | Turns a brief into a complete new Search campaign: ad groups, keywords, starting negatives, ads, sitelinks, callouts, and settings, all paused. | A build plan to approve, Google Ads Editor import files, and a rollback file | [Guide](google-ads-campaign-builder.md) |
| google-ads-rsa-asset-writer | Writes responsive search ads, sitelinks, callouts, and structured snippets from approved claims only, and checks character limits, ad policies, and every claim with a script. | A copy table with character counts and check results, a change set, and Editor import files, with new ads paused | [Guide](google-ads-rsa-asset-writer.md) |
| google-ads-headline-optimizer | Reviews how each headline in a live ad performs, compares the ad with competitor ads, keeps the lines that work, replaces at most three that clearly lag, and plans a test of the change. | A headline review, the new headline set, a test plan, and a change set | [Guide](google-ads-headline-optimizer.md) |

### Review and clean up

| Skill | What it does | You get | Guide |
|---|---|---|---|
| google-ads-search-terms-to-negatives | Reviews the search terms report and proposes negative keywords and new paused keywords. It calls a search wasted only when its clicks prove it, and checks that no negative blocks a converting search, a keyword, or a protected term. | A review, a proposals file, and a change set | [Guide](google-ads-search-terms-to-negatives.md) |
| google-ads-ai-max-pmax-review | Reviews AI Max and Performance Max from your side: spend by channel, brand and irrelevant search terms, brand exclusions, the landing pages Google picked, placements, and conversion actions. | A review with findings and evidence, a change set, and manual steps for settings no tool can change | [Guide](google-ads-ai-max-pmax-review.md) |
| google-ads-recommendations-triage | Sorts Google's recommendations into accept, reject, or test against your target and break-even, with a reason that names the numbers, and checks which ones Google is set to auto-apply. | A verdict for every recommendation, a change set for the accepted ones, dismiss steps, and experiment plans | [Guide](google-ads-recommendations-triage.md) |

### Ship and track

| Skill | What it does | You get | Guide |
|---|---|---|---|
| google-ads-apply-changes | Checks proposed changes against the live account, shows a preview, waits for your approval, and applies them through a connector that can write, or as Google Ads Editor files. | A preview, then changes read back from the account, or Editor files with a manifest and rollback files | [Guide](google-ads-apply-changes.md) |
| google-ads-change-log | Logs every change with its reason, evidence, and review date, lists what's due for review, and reconciles the log against the account's change history. | `.agents/google-ads-change-log.csv`, and summaries in the chat | [Guide](google-ads-change-log.md) |

---

## The files they share

The skills pass work to each other through files in your project folder. In a chat without a project folder, Claude hands you the files to download; attach them in your next Google Ads chat.

| File | Written by | Read by |
|---|---|---|
| `.agents/google-ads-context.md` | google-ads-account-context | All of them |
| `google-ads-data/<end-date>/*.csv` | google-ads-data-pull, and any skill that pulls its own data | Any skill that analyzes data |
| `google-ads-copy/<date>-<name>.json` | google-ads-rsa-asset-writer and google-ads-headline-optimizer | Their checker and builder scripts |
| `google-ads-changes/<date>-<name>.json` | Every skill that proposes changes | google-ads-apply-changes and google-ads-change-log |
| `.agents/google-ads-change-log.csv` | google-ads-change-log, or google-ads-apply-changes when the log skill isn't installed | All of them |

The change set is the hand-off point. The six skills in the middle never apply anything themselves: they write a change set, with the reason and evidence for each change, and apply-changes takes it from there. When apply-changes isn't installed, each skill also gives you Editor import files or step-by-step instructions instead.

---

## Common workflows

| Goal | Skills, in order |
|---|---|
| Set up a new account with Claude | account-context, then data-pull for a first look |
| Launch a new Search campaign | campaign-builder, rsa-asset-writer for more ad options, apply-changes, change-log |
| Monthly cleanup | data-pull, search-terms-to-negatives, recommendations-triage, apply-changes, change-log |
| Refresh the ads in an ad group | headline-optimizer for a live ad, or rsa-asset-writer for new ads, then apply-changes and change-log |
| Check what Performance Max or AI Max is doing | data-pull, ai-max-pmax-review, apply-changes, change-log |
| Explain a change in results | data-pull, with change-log to see what changed and when |
| Follow up on past changes | change-log for what's due for review, then data-pull to measure it |

---

## How data gets in and changes get out

- **Reading the account:** through a connected Google Ads tool, such as Google's official Google Ads MCP server or a third-party connector. Without one, each skill tells you which CSV exports to download from Google Ads or Google Ads Editor.
- **Applying changes:** through a connector that can write the change, or as Google Ads Editor import files you review and post yourself. Settings no tool can change come as numbered steps in the Google Ads interface.

---

## Rules every skill follows

- **Read only** until you approve a specific batch of changes after seeing it.
- **Never delete anything.** Pause instead.
- **New items start paused:** keywords, ads, ad groups, and campaigns.
- **Every number comes from code,** not from the model's arithmetic.
- **Missing data is marked MISSING,** never estimated.
- **Ad copy uses only approved offers and proof** from the context file or an approved-claims file.

---

## Where to start

1. Install google-ads-account-context and run it once.
2. Install google-ads-data-pull, google-ads-apply-changes, and google-ads-change-log. Most work goes through them.
3. Add the build, write, and review skills you need.

Each guide covers installing and testing its skill. The area's skill folders and their one-line summaries are in the [Google Ads README](../../google-ads/README.md).
