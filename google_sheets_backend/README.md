# Automatic Apps Script deployment

The `Deploy Google Sheets backend` GitHub Actions workflow runs when files under `google_sheets_backend/` change on `main`. It pushes the Apps Script source, creates a version, and updates the existing web-app deployment so the endpoint URL stays the same. You can also start it from **GitHub → Actions → Deploy Google Sheets backend → Run workflow**.

## One-time setup

1. In the Apps Script project, enable the **Google Apps Script API** for its associated Google Cloud project.
2. Get the project **Script ID** from Apps Script **Project Settings**.
3. Get the existing web-app **Deployment ID** from Apps Script **Deploy → Manage deployments**. Use the deployment ID itself, not the `/exec` URL.
4. On a trusted machine, install the `@google/clasp` CLI, run `clasp login`, and authorize a Google account that can edit the script and deployment. Copy the resulting `~/.clasprc.json` file's full contents; that becomes the `CLASP_CREDENTIALS` value.
5. In the GitHub repository, open **Settings → Secrets and variables → Actions** and add these repository secrets:
   - `APPS_SCRIPT_ID` — the Script ID from Project Settings.
   - `APPS_SCRIPT_DEPLOYMENT_ID` — the existing web-app deployment ID.
   - `CLASP_CREDENTIALS` — the full JSON content of the authenticated account's `.clasprc.json` file.
6. Keep `SHEET_ID` and `SHARED_TOKEN` in Apps Script **Project Settings → Script Properties** as before; they are not needed by the workflow.

Do not commit `.clasprc.json` or paste its contents into source files. It contains a refresh token and should only be saved as a GitHub secret. The account used for `CLASP_CREDENTIALS` must have permission to update the existing deployment. The script manifest keeps the web app executable anonymously because the Flet app calls it directly; requests are still checked against `SHARED_TOKEN` in `Code.gs`.

The workflow updates the existing deployment ID rather than creating a new endpoint on every commit. A failed run leaves the previous deployed version active; inspect its log in **GitHub → Actions** before retrying.
