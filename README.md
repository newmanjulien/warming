# Email Warming Tool

A minimal Python script for sending a single personalized plain-text email per contact via Namecheap Private Email.

## Setup

### 1. Create a virtual environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Namecheap Private Email credentials

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Edit `.env` with your Namecheap Private Email credentials:

```env
EMAIL_ADDRESS=you@yourdomain.com
EMAIL_PASSWORD=your_email_password
SMTP_SERVER=mail.privateemail.com
```

The script connects over SSL on port `465`.

### 3. Edit `contacts.csv`

`contacts.csv` uses these columns:

```csv
FirstName,Email,Sent
```

- For new contacts, fill in `FirstName` and `Email`, and leave `Sent` empty.
- Do not modify `Sent` after an email is sent — the script updates it automatically after each successful send.

### 4. Edit email templates

Edit the plain-text files inside `templates/`:

- `templates/subject.txt` — Subject line.
- `templates/body.txt` — Plain-text email body.

Use `{{ FirstName }}` anywhere you want the contact's first name inserted.

## Running (Day-to-Day Usage)

After the initial setup above, each time you want to send emails:

1. Open a terminal and navigate to this project folder.
2. Add any new contacts to `contacts.csv`.
3. Activate the virtual environment and run the script:

```bash
source .venv/bin/activate
python main.py
```

*(On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` instead of `source .venv/bin/activate`.)*

When you're finished, you can exit the virtual environment with:

```bash
deactivate
```

Each run:
- Sends up to `MAX_EMAILS_PER_RUN` (default `10`) unsent emails from `contacts.csv`, waiting a random 15–45 seconds between sends.
- Updates `contacts.csv` safely after each successful send and prints a summary at the end.

## Automated Scheduled Runs (GitHub Actions)

The workflow in `.github/workflows/send-emails.yml` runs `python main.py` automatically on a schedule and commits the updated `contacts.csv` back to `main`.

### One-Time Setup on GitHub

1. In your private GitHub repository, go to **Settings → Secrets and variables → Actions → New repository secret** and add:
   - `EMAIL_ADDRESS`
   - `EMAIL_PASSWORD`
   - `SMTP_SERVER`
2. Go to the **Actions** tab, select **Send Warming Emails**, and click **Run workflow** to test a manual run.

### Managing Contacts & Schedule

- **Add contacts:** Edit `contacts.csv` directly on GitHub.com (or locally and `git push`). Avoid editing `contacts.csv` while a workflow run is actively in progress.
- **Change schedule:** Edit the `cron` line in `.github/workflows/send-emails.yml` (times are in UTC; default is `35 14 * * 1-5`, i.e., weekdays at 9:35 AM EST / 10:35 AM EDT).
- **Note:** GitHub automatically pauses scheduled workflows if a repository has no commits for 60 consecutive days; clicking **Enable workflow** in the Actions tab resumes it.
