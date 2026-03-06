# Calendar Availability — TextExpander Snippet

Type `;avail` anywhere on your Mac and instantly paste your free slots for next week:

```
Here's my availability next week (all times CT):

• Monday 3/10: 11:30am–1pm, 3–4:30pm
• Tuesday 3/11: 12–4:30pm
• Wednesday 3/12: Fully booked
• Thursday 3/13: 11:30am–12:30pm, 2:30–4:30pm
• Friday 3/14: 11:30am–4:30pm

Let me know what works for you!
```

Works in Gmail, Slack, iMessage, Notion — anywhere you type.

---

## How It Works

A Python script reads your Google Calendar via the API, finds free blocks within your configured working hours, adds buffers around meetings, and formats it as a human-readable message. TextExpander runs the script on keypress and inserts the output.

---

## Requirements

- macOS with [TextExpander](https://textexpander.com)
- Python 3.10+ (via Homebrew: `brew install python`)
- A Google account with Google Calendar

---

## Setup

### Step 1 — Install Python dependencies

```bash
pip3 install --break-system-packages google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

---

### Step 2 — Set up Google Calendar API credentials

This is the most involved step but you only do it once.

#### 2a. Create a Google Cloud project

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Click the project dropdown at the top → **New Project**
3. Name it anything (e.g. "Availability Script") → **Create**
4. Make sure the new project is selected in the dropdown

#### 2b. Enable the Google Calendar API

1. In the left sidebar, go to **APIs & Services** → **Library**
2. Search for **Google Calendar API**
3. Click it → **Enable**

#### 2c. Configure the OAuth consent screen

1. Go to **APIs & Services** → **OAuth consent screen**
2. Select **External** → **Create**
3. Fill in required fields:
   - App name: anything (e.g. "Availability Script")
   - User support email: your Gmail
   - Developer contact email: your Gmail
4. Click **Save and Continue** through the Scopes screen (no changes needed)
5. On the **Test users** screen → click **Add Users** → add your Gmail address
   - This is critical. If you skip this, you'll get an "Access blocked" error when authenticating.
6. Click **Save and Continue** → **Back to Dashboard**

#### 2d. Create OAuth credentials

1. Go to **APIs & Services** → **Credentials**
2. Click **Create Credentials** → **OAuth client ID**
3. Application type: **Desktop app**
4. Name it anything → **Create**
5. Click **Download JSON** on the confirmation screen
6. Rename the downloaded file to `availability_credentials.json`
7. Move it to your home folder:
   ```bash
   mv ~/Downloads/availability_credentials.json ~/availability_credentials.json
   ```

---

### Step 3 — Place the script

Save `cal_availability.py` somewhere permanent. Your home folder works:

```bash
cp cal_availability.py ~/cal_availability.py
```

Or keep it anywhere — just note the full path for Step 5.

---

### Step 4 — Configure the script

Open `cal_availability.py` and edit the config section at the top:

```python
TIMEZONE    = ZoneInfo("America/Chicago")   # your timezone
WORK_START  = datetime.time(11, 30)          # earliest slot to show
WORK_END    = datetime.time(16, 30)          # latest slot to show
MIN_BLOCK_MINS = 30                          # ignore blocks shorter than this
BUFFER_MINS    = 15                          # padding added around each event
```

Common timezone strings: `America/New_York`, `America/Chicago`, `America/Denver`, `America/Los_Angeles`

---

### Step 5 — Authorize (one time only)

Run the script once in Terminal to trigger the Google OAuth browser flow:

```bash
python3 ~/cal_availability.py
```

- A browser window opens asking you to sign in to Google
- You may see a warning that the app isn't verified — click **Advanced** → **Go to [app name] (unsafe)**
  - This is expected for personal OAuth apps in testing mode. You created this app yourself.
- Select your Google account and click **Allow**
- The terminal prints your availability — auth is complete
- A token is saved at `~/availability_token.json`. Future runs use this token silently.

**If you see "Access blocked: Authorization Error"** → you skipped adding yourself as a test user in Step 2c. Go back and add your Gmail under Test users.

---

### Step 6 — Set up the TextExpander snippet

1. Open **TextExpander** → click **+** to create a new snippet
2. Set **Content** type to **Shell Script**
3. Paste the following (replace the path with wherever you saved the script):
   ```bash
   #!/bin/zsh
   /opt/homebrew/bin/python3 "/Users/YOUR_USERNAME/cal_availability.py"
   ```
4. Set the abbreviation to `;avail`
5. Make sure **"Expand immediately"** is checked

> **Important:** Use the full path to `python3` — not just `python3`. TextExpander runs snippets in a minimal shell environment that doesn't have your PATH, so `python3` alone will silently expand to nothing. Find yours with `which python3` in Terminal.

---

## Customization

All settings are at the top of the script:

| Setting | Default | What it does |
|---|---|---|
| `TIMEZONE` | `America/Chicago` | Timezone for all output |
| `WORK_START` | `11:30 AM` | Earliest slot shown |
| `WORK_END` | `4:30 PM` | Latest slot shown |
| `MIN_BLOCK_MINS` | `30` | Minimum free window to list |
| `BUFFER_MINS` | `15` | Auto-buffer added around each event |

---

## Troubleshooting

**"No module named google"**
Re-run the pip install from Step 1.

**TextExpander expands to nothing**
Make sure your snippet starts with `#!/bin/zsh` and uses the full path to python3 (e.g. `/opt/homebrew/bin/python3`). Run `which python3` in Terminal to find yours.

**"Shell Script snippet has no shell task specifier (#!)"**
Add `#!/bin/zsh` as the very first line of your TextExpander snippet.

**"Access blocked" during auth**
Add your Gmail as a test user in the OAuth consent screen (Step 2c).

**Token expired errors**
Delete `~/availability_token.json` and run the script in Terminal again to re-authenticate.

**Shows wrong times**
Update `TIMEZONE` in the config to match your local timezone.

---

## Variations to add

- `;availthis` — current week instead of next week
- `;avail2` — two weeks out
- `;availshort` — times only, no intro sentence
