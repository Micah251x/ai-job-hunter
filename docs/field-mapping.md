# Field mapping

How each source's API response maps onto the `Job` model.

## Lever

API: `https://api.lever.co/v0/postings/{company}?mode=json`

| Job field | Lever source | Transformation |
|---|---|---|
| source | none (not in the JSON) | Always `JobSource.LEVER`; this adapter only handles Lever jobs |
| company | not in the JSON; the `{company}` part of the url | Passed into the adapter as a slug; model lowercases it |
| source_job_id | `id` | None |
| title | `text` | None |
| url | `hostedUrl` | None |
| location_raw | `categories.allLocations` (fallback `categories.location`) | Join the list into one string with `"; "` |
| remote_status | `workplaceType` | Lookup table (see Decisions) |
| description | `descriptionPlain` + `lists` (each section's `text` heading + `content` bullets) + `additionalPlain` | Combine in that order; strip HTML tags from the `lists` bullets |
| salary_min / salary_max / salary_currency | `salaryRange` | Map min / max / currency if present, otherwise `None` |
| posted_at | `createdAt` | Epoch milliseconds → divide by 1000 → aware datetime in UTC |

## Decisions

- **remote_status:** trust `workplaceType` over `categories.location`, because it’s a fixed-choice field Lever built for this (remote / hybrid / on-site), while location is free text a recruiter types and can say anything.

  | Lever `workplaceType` | `RemoteStatus` |
  |---|---|
  | `"remote"` | `REMOTE` |
  | `"hybrid"` | `HYBRID` |
  | `"on-site"` | `ONSITE` |
  | anything else or missing | `UNKNOWN` |

  The adapter records what the posting says. Whether I want the job is decided by the deterministic filter.

- **description:** `descriptionPlain` alone is only the intro paragraph. The requirements are in lists, and compensation is in additionalPlain.

- **salary:** `salaryRange` was empty in every sample. Some companies (e.g. Minted) put salary in free text instead. I don't parse it because every company formats it differently (Minted has three geographic tiers). The LLM still sees it because `additionalPlain` is included in the description, and the LLM reads the full description.

- **Not mapped:** `categories.commitment` (e.g. "Seasonal"). No `Job` field for it; the title filter covers it for now.

## Himalayas

API: `https://himalayas.app/jobs/api/search?q={search term}&page={n}` (free, no key, 20 jobs per page). Jobs are in the `jobs` array.

| Job field | Himalayas source | Transformation |
|---|---|---|
| source | none | Always `JobSource.HIMALAYAS` |
| company | `companySlug` | None (already lowercase, URL-safe) |
| source_job_id | `guid` | Last path segment of the URL, e.g. `senior-software-engineer-8699633569` |
| title | `title` | None |
| url | `applicationLink` | None |
| location_raw | `locationRestrictions` | Join the country list with `"; "`; `None` when the list is empty |
| remote_status | none | Always `RemoteStatus.REMOTE` (Himalayas only lists remote jobs) |
| description | `description` | Strip HTML |
| salary_min / salary_max / salary_currency | `minSalary` / `maxSalary` / `currency` | Only when `salaryPeriod` is `"annual"`, otherwise `None` |
| posted_at | `pubDate` | Epoch **seconds** (not milliseconds like Lever) → aware datetime in UTC |

## Decisions

- **source_job_id:** there is no `id` field. The last segment of `guid` is unique and stable, and contains no `#`.

- **description:** `excerpt` is a one-line teaser. `description` is the full posting as HTML (`<p>`, `<ul>`, `<strong>`), so the HTML stripper must turn `</p>` and `<br>` into line breaks, not just `</li>`. Move the stripper from `lever.py` into a shared helper both adapters use.

- **salary:** samples include `monthly` (2,000–3,000) and `hourly` (20–30) amounts. Only `annual` salaries are kept, same rule as Lever, so a monthly figure never looks like a tiny yearly salary.

- **location_raw:** `locationRestrictions` is the list of countries a remote job is open to, not a city. An empty list means worldwide. In the sample, 16 of 20 PHP jobs were restricted to countries outside the US, so the filter needs a country rule: reject a remote job whose country list is non-empty and doesn't include the United States.

- **Not mapped:** `excerpt`, `expiryDate`, `employmentType`, `seniority`, `categories`, `parentCategories`, `timezoneRestrictions`, `companyName`, `companyLogo`. The LLM sees seniority and employment type in the description.
