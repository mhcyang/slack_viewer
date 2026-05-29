# Slack Archive Viewer

A tool for searching and browsing Slack export data.

## How to Use

### Mac Users

1. Double-click the `start_mac.command` file.
2. If you see `cannot be opened`, right-click and select **Open**.
3. Your browser will open automatically. Enter the Slack export folder path.

### Windows Users

1. Double-click the `start_windows.bat` file.
2. Your browser will open automatically. Enter the Slack export folder path.

### Manual Run

1. Open Terminal or Command Prompt.
2. Navigate to this folder.
3. Run `python3 slack_viewer.py` on Mac or `python slack_viewer.py` on Windows.
4. Open your browser and visit [http://127.0.0.1:8080](http://127.0.0.1:8080).

## System Requirements

- Python 3.7 or higher
- Flask (installed automatically)

## Features

- 🔍 Full-text Search — Search all message content
- 💬 Browse Conversations — View complete chat history
- 👤 User Filter — Filter messages by sender
- 📅 Date Filter — Set a date range for search
- 📎 Attachments — Display file attachment information
- 😀 Reactions — Show message reactions

## Notes

- First-time use requires configuring the Slack export folder path.
- The path should contain `users.json` and channel subfolders.
- Do not close the terminal window while the server is running.
