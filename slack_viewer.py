#!/usr/bin/env python3
"""
Slack Archive Viewer - Standalone Version
A web application to search and browse Slack export data

Author:  Mark Yang
Version: 1.2.0
Updated: 2026-04-15

Usage:
    1. Install dependency: pip install flask
    2. Run: python slack_viewer.py
    3. Open browser: http://127.0.0.1:8080
"""

__version__ = '1.2.0'
__author__ = 'Mark Yang'
__updated__ = '2026-04-15'

import json
import os
import re
import sys
import webbrowser
from datetime import datetime
from pathlib import Path
from functools import lru_cache
import secrets
import threading
import mimetypes

try:
    from flask import Flask, request, jsonify, redirect, url_for, send_file
except ImportError:
    print("=" * 50)
    print("Error: Flask is required")
    print("Please run: pip install flask")
    print("=" * 50)
    sys.exit(1)

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# Global state
SLACK_DUMP_PATH = None
cache_version = 0

# ============================================================
# HTML Templates (embedded)
# ============================================================

SETUP_HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Setup - Slack Archive Viewer</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Lato:wght@400;700;900&display=swap" rel="stylesheet">
    <style>
        :root {
            --primary-color: #4A154B;
            --accent-color: #1264A3;
            --accent-hover: #0B4C8C;
            --success-color: #2EB67D;
            --error-color: #E01E5A;
            --bg-color: #F4EDE4;
            --card-bg: #FFFFFF;
            --text-color: #1D1C1D;
            --text-muted: #616061;
            --border-color: #DDDDDD;
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Lato', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg-color);
            color: var(--text-color);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }
        .setup-container { width: 100%; max-width: 520px; }
        .logo { text-align: center; margin-bottom: 32px; }
        .logo svg { width: 80px; height: 80px; color: var(--primary-color); }
        .logo h1 { font-size: 28px; font-weight: 900; color: var(--primary-color); margin-top: 16px; }
        .logo p { color: var(--text-muted); margin-top: 8px; }
        .card {
            background: var(--card-bg);
            border-radius: 12px;
            padding: 32px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
        }
        .card h2 { font-size: 20px; margin-bottom: 8px; }
        .card > p { color: var(--text-muted); font-size: 14px; margin-bottom: 24px; line-height: 1.5; }
        .form-group { margin-bottom: 20px; }
        .form-label { display: block; font-weight: 700; font-size: 14px; margin-bottom: 8px; }
        .form-input {
            width: 100%;
            padding: 12px 16px;
            border: 1px solid var(--border-color);
            border-radius: 8px;
            font-size: 15px;
            font-family: monospace;
        }
        .form-input:focus { outline: none; border-color: var(--accent-color); box-shadow: 0 0 0 3px rgba(18, 100, 163, 0.15); }
        .form-hint { font-size: 12px; color: var(--text-muted); margin-top: 6px; }
        .submit-btn {
            width: 100%;
            padding: 14px;
            background: var(--accent-color);
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: 700;
            cursor: pointer;
        }
        .submit-btn:hover { background: var(--accent-hover); }
        .alert { padding: 12px 16px; border-radius: 8px; margin-bottom: 20px; font-size: 14px; }
        .alert-error { background: #FDE7EB; color: var(--error-color); border: 1px solid #F8C9D2; }
        .alert-success { background: #E6F7EF; color: #0B6E4F; border: 1px solid #B8E6D0; }
        .example-box {
            background: #F8F8F8;
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 16px;
            margin-top: 24px;
        }
        .example-box h4 { font-size: 13px; text-transform: uppercase; color: var(--text-muted); margin-bottom: 12px; }
        .example-box code {
            display: block;
            font-family: monospace;
            font-size: 13px;
            padding: 8px 12px;
            background: white;
            border-radius: 4px;
            margin-bottom: 8px;
            word-break: break-all;
        }
        .features { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 32px; }
        .feature { text-align: center; padding: 16px; }
        .feature-icon { font-size: 32px; margin-bottom: 8px; }
        .feature-title { font-weight: 700; font-size: 14px; margin-bottom: 4px; }
        .feature-desc { font-size: 12px; color: var(--text-muted); }
        .setup-footer { text-align: center; margin-top: 24px; font-size: 12px; color: var(--text-muted); }
        .setup-footer span { opacity: 0.6; }
        .submit-btn { transition: all 0.15s; font-family: inherit; }
        .submit-btn:hover { box-shadow: 0 4px 12px rgba(18, 100, 163, 0.25); transform: translateY(-1px); }
        .form-input { font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace; transition: all 0.15s; }
    </style>
</head>
<body>
    <div class="setup-container">
        <div class="logo">
            <svg viewBox="0 0 24 24" fill="currentColor">
                <path d="M5.042 15.165a2.528 2.528 0 0 1-2.52 2.523A2.528 2.528 0 0 1 0 15.165a2.527 2.527 0 0 1 2.522-2.52h2.52v2.52zM6.313 15.165a2.527 2.527 0 0 1 2.521-2.52 2.527 2.527 0 0 1 2.521 2.52v6.313A2.528 2.528 0 0 1 8.834 24a2.528 2.528 0 0 1-2.521-2.522v-6.313zM8.834 5.042a2.528 2.528 0 0 1-2.521-2.52A2.528 2.528 0 0 1 8.834 0a2.528 2.528 0 0 1 2.521 2.522v2.52H8.834zM8.834 6.313a2.528 2.528 0 0 1 2.521 2.521 2.528 2.528 0 0 1-2.521 2.521H2.522A2.528 2.528 0 0 1 0 8.834a2.528 2.528 0 0 1 2.522-2.521h6.312zM18.956 8.834a2.528 2.528 0 0 1 2.522-2.521A2.528 2.528 0 0 1 24 8.834a2.528 2.528 0 0 1-2.522 2.521h-2.522V8.834zM17.688 8.834a2.528 2.528 0 0 1-2.523 2.521 2.527 2.527 0 0 1-2.52-2.521V2.522A2.527 2.527 0 0 1 15.165 0a2.528 2.528 0 0 1 2.523 2.522v6.312zM15.165 18.956a2.528 2.528 0 0 1 2.523 2.522A2.528 2.528 0 0 1 15.165 24a2.527 2.527 0 0 1-2.52-2.522v-2.522h2.52zM15.165 17.688a2.527 2.527 0 0 1-2.52-2.523 2.526 2.526 0 0 1 2.52-2.52h6.313A2.527 2.527 0 0 1 24 15.165a2.528 2.528 0 0 1-2.522 2.523h-6.313z"/>
            </svg>
            <h1>Slack Archive Viewer</h1>
            <p>Search and browse Slack export data</p>
        </div>
        <div class="card">
            <h2>🔧 Configure Data Path</h2>
            <p>Enter the full path to your Slack dump export folder.</p>
            __ERROR_HTML__
            __SUCCESS_HTML__
            <form method="POST" action="/setup">
                <div class="form-group">
                    <label class="form-label">Slack Dump Folder Path</label>
                    <input type="text" name="path" class="form-input" placeholder="/path/to/slackdump_folder" value="__CURRENT_PATH__" required>
                    <p class="form-hint">Folder should contain users.json and channel subfolders</p>
                </div>
                <button type="submit" class="submit-btn">✓ Confirm and Load Data</button>
            </form>
            <div class="example-box">
                <h4>📂 Path Examples</h4>
                <code>/Users/username/slackdump_20260107</code>
                <code>C:\\Users\\Name\\slack_backup</code>
            </div>
        </div>
        <div class="features">
            <div class="feature"><div class="feature-icon">🔍</div><div class="feature-title">Full-text Search</div><div class="feature-desc">Search all messages</div></div>
            <div class="feature"><div class="feature-icon">💬</div><div class="feature-title">Browse Conversations</div><div class="feature-desc">View complete chat history</div></div>
            <div class="feature"><div class="feature-icon">👤</div><div class="feature-title">User Filter</div><div class="feature-desc">Filter by sender</div></div>
            <div class="feature"><div class="feature-icon">📅</div><div class="feature-title">Date Filter</div><div class="feature-desc">Search by date range</div></div>
        </div>
        <div class="setup-footer"><span>Slack Archive Viewer v__VERSION__ &middot; by __AUTHOR__ &middot; Updated __UPDATED__</span></div>
    </div>
</body>
</html>'''

INDEX_HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Slack Archive Viewer</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Lato:wght@400;700;900&display=swap" rel="stylesheet">
    <style>
        :root {
            --sidebar-bg: #3F0E40;
            --sidebar-hover: #350D36;
            --sidebar-active: #1164A3;
            --sidebar-text: rgba(255, 255, 255, 0.7);
            --sidebar-text-active: #FFFFFF;
            --main-bg: #FFFFFF;
            --main-text: #1D1C1D;
            --border-color: #E8E8E8;
            --hover-bg: #F8F8F8;
            --accent-color: #1264A3;
            --accent-hover: #0B4C8C;
            --search-bg: #421F44;
            --message-hover: #F8F8F8;
            --timestamp-color: #616061;
            --link-color: #1264A3;
            --code-bg: #F8F8F8;
            --reaction-bg: #F0F0F0;
            --reaction-border: #E0E0E0;
            --target-highlight: #FFF9E6;
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Lato', -apple-system, BlinkMacSystemFont, sans-serif; background: var(--main-bg); color: var(--main-text); height: 100vh; overflow: hidden; }
        .app-container { display: flex; height: 100vh; }
        .sidebar { width: 260px; background: var(--sidebar-bg); color: var(--sidebar-text); display: flex; flex-direction: column; flex-shrink: 0; }
        .sidebar-header { padding: 12px 16px; border-bottom: 1px solid rgba(255, 255, 255, 0.1); display: flex; align-items: center; justify-content: space-between; }
        .workspace-name { font-weight: 900; font-size: 18px; color: var(--sidebar-text-active); display: flex; align-items: center; gap: 8px; }
        .workspace-name svg { width: 20px; height: 20px; }
        .settings-link { text-decoration: none; font-size: 16px; opacity: 0.7; transition: opacity 0.2s; }
        .settings-link:hover { opacity: 1; }
        .sidebar-search { padding: 12px 16px; }
        .search-box { background: var(--search-bg); border: 1px solid rgba(255, 255, 255, 0.2); border-radius: 6px; padding: 8px 12px; color: white; font-size: 13px; width: 100%; outline: none; font-family: inherit; transition: all 0.15s; }
        .search-box:focus { border-color: rgba(255, 255, 255, 0.5); background: rgba(255, 255, 255, 0.15); box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.1); }
        .search-box::placeholder { color: rgba(255, 255, 255, 0.5); }
        .sidebar-section { padding: 8px 0; flex: 1; overflow: hidden; display: flex; flex-direction: column; }
        .section-title { padding: 6px 16px; font-size: 11px; font-weight: 700; color: rgba(255, 255, 255, 0.5); text-transform: uppercase; letter-spacing: 0.5px; }
        .channel-list { flex: 1; overflow-y: auto; padding: 2px 0; }
        .channel-item { padding: 5px 16px 5px 20px; font-size: 14px; cursor: pointer; display: flex; align-items: center; gap: 6px; margin: 1px 8px; border-radius: 6px; }
        .channel-item:hover { background: rgba(255, 255, 255, 0.08); }
        .channel-item.active { background: var(--sidebar-active); color: var(--sidebar-text-active); }
        .channel-icon { font-size: 13px; opacity: 0.7; width: 18px; text-align: center; flex-shrink: 0; }
        .channel-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .filters-section { padding: 12px 16px; border-top: 1px solid rgba(255, 255, 255, 0.1); }
        .filter-group { margin-bottom: 10px; }
        .filter-label { font-size: 10px; font-weight: 700; margin-bottom: 4px; display: block; text-transform: uppercase; letter-spacing: 0.5px; color: rgba(255, 255, 255, 0.5); }
        .filter-input, .filter-select { width: 100%; padding: 7px 10px; border: 1px solid rgba(255, 255, 255, 0.15); border-radius: 6px; background: var(--search-bg); color: var(--sidebar-text-active); font-size: 13px; outline: none; font-family: inherit; transition: all 0.15s; }
        .filter-input:focus, .filter-select:focus { border-color: rgba(255, 255, 255, 0.4); background: rgba(255, 255, 255, 0.1); }
        .sidebar-footer { padding: 10px 16px; border-top: 1px solid rgba(255, 255, 255, 0.08); font-size: 11px; color: rgba(255, 255, 255, 0.3); text-align: center; flex-shrink: 0; }
        .search-btn { width: 100%; padding: 10px; background: var(--accent-color); color: white; border: none; border-radius: 6px; font-size: 14px; font-weight: 700; cursor: pointer; margin-top: 8px; font-family: inherit; transition: all 0.15s; }
        .search-btn:hover { background: var(--accent-hover); box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2); }
        .main-content { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
        .main-header { padding: 14px 24px; border-bottom: 1px solid var(--border-color); display: flex; align-items: center; justify-content: space-between; background: white; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04); position: relative; z-index: 1; }
        .header-left { display: flex; align-items: center; gap: 12px; }
        .back-btn { background: none; border: none; cursor: pointer; padding: 6px; border-radius: 4px; display: none; align-items: center; justify-content: center; }
        .back-btn:hover { background: var(--hover-bg); }
        .back-btn svg { width: 20px; height: 20px; }
        .header-title { font-size: 18px; font-weight: 700; }
        .header-subtitle { font-size: 12px; color: var(--timestamp-color); }
        .result-count { font-size: 14px; color: var(--timestamp-color); }
        .date-selector { padding: 4px 8px; border: 1px solid var(--border-color); border-radius: 4px; font-size: 13px; outline: none; }
        .messages-container { flex: 1; overflow-y: auto; padding: 16px 24px; scroll-behavior: smooth; }
        .message { display: flex; gap: 12px; padding: 10px 12px; border-radius: 8px; margin: 0 -4px; position: relative; }
        .message.clickable { cursor: pointer; }
        .message:hover { background: var(--message-hover); }
        .message.target { background: #FEF9E7; border-left: 3px solid #F2C744; margin-left: -7px; padding-left: 15px; }
        .avatar { width: 40px; height: 40px; border-radius: 8px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; color: white; font-weight: 700; font-size: 16px; }
        .avatar img { width: 100%; height: 100%; border-radius: 8px; object-fit: cover; }
        .message-content { flex: 1; min-width: 0; }
        .message-header { display: flex; align-items: baseline; gap: 8px; margin-bottom: 4px; flex-wrap: wrap; }
        .user-name { font-weight: 700; font-size: 15px; }
        .channel-badge { font-size: 12px; color: var(--link-color); background: rgba(18, 100, 163, 0.08); padding: 2px 8px; border-radius: 10px; cursor: pointer; font-weight: 600; transition: all 0.1s; }
        .channel-badge:hover { background: rgba(18, 100, 163, 0.16); }
        .timestamp { font-size: 12px; color: var(--timestamp-color); }
        .message-text { font-size: 15px; line-height: 1.5; word-wrap: break-word; }
        .message-text a { color: var(--link-color); text-decoration: none; }
        .message-text a:hover { text-decoration: underline; }
        .message-files { margin-top: 8px; display: flex; flex-direction: column; gap: 8px; }
        .message-reactions { margin-top: 8px; display: flex; flex-wrap: wrap; gap: 6px; }
        .reaction { display: inline-flex; align-items: center; gap: 5px; padding: 4px 10px; background: #F0F4FF; border: 1px solid #D8E2F4; border-radius: 16px; font-size: 12px; cursor: default; transition: all 0.1s; }
        .reaction:hover { background: #E4ECFA; border-color: #C0D0EA; }
        .reaction span:first-child { font-size: 14px; }
        .loading { display: flex; align-items: center; justify-content: center; padding: 40px; color: var(--timestamp-color); }
        .loading-spinner { width: 24px; height: 24px; border: 3px solid var(--border-color); border-top-color: var(--accent-color); border-radius: 50%; animation: spin 1s linear infinite; margin-right: 12px; }
        @keyframes spin { to { transform: rotate(360deg); } }
        .empty-state { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 80px 20px; color: var(--timestamp-color); text-align: center; }
        .empty-state svg { width: 64px; height: 64px; margin-bottom: 20px; opacity: 0.3; }
        .empty-state h3 { font-size: 17px; color: var(--main-text); margin-bottom: 6px; font-weight: 700; }
        .empty-state p { font-size: 14px; line-height: 1.5; max-width: 360px; }
        .highlight { background: #FCEBB6; padding: 1px 4px; border-radius: 3px; font-weight: 500; }
        .date-divider { display: flex; align-items: center; margin: 20px 0 12px; }
        .date-divider-line { flex: 1; height: 1px; background: var(--border-color); }
        .date-divider-text { padding: 5px 14px; font-size: 12px; font-weight: 700; color: var(--timestamp-color); background: white; border: 1px solid var(--border-color); border-radius: 16px; white-space: nowrap; }
        .view-context { font-size: 12px; color: var(--link-color); cursor: pointer; margin-left: auto; }
        .view-context:hover { text-decoration: underline; }
        ::-webkit-scrollbar { width: 8px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: rgba(0, 0, 0, 0.2); border-radius: 4px; }
        .sidebar ::-webkit-scrollbar-thumb { background: rgba(255, 255, 255, 0.2); }

        /* Code block styles */
        .message-text pre { background: #F6F6F6; border: 1px solid var(--border-color); border-radius: 6px; padding: 12px 16px; margin: 8px 0; overflow-x: auto; font-size: 13px; line-height: 1.5; }
        .message-text pre code { background: none; padding: 0; font-size: 13px; color: #333; }
        .message-text code.inline-code { background: #F0F0F0; padding: 2px 5px; border-radius: 3px; font-size: 13px; color: #D72B3F; }
        .message-text del { color: var(--timestamp-color); }
        .message-text blockquote { border-left: 4px solid var(--border-color); padding-left: 12px; margin: 4px 0; color: #555; }

        /* Enhanced file items */
        .file-item { display: flex; align-items: center; gap: 10px; padding: 10px 14px; background: var(--hover-bg); border: 1px solid var(--border-color); border-radius: 8px; font-size: 13px; cursor: pointer; transition: all 0.15s ease; max-width: 360px; }
        .file-item:hover { background: #EEF3F8; border-color: var(--accent-color); box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06); transform: translateY(-1px); }
        .file-icon { width: 36px; height: 36px; border-radius: 6px; display: flex; align-items: center; justify-content: center; font-size: 18px; flex-shrink: 0; }
        .file-icon.img-type { background: #E8F5E9; }
        .file-icon.vid-type { background: #FCE4EC; }
        .file-icon.aud-type { background: #FFF3E0; }
        .file-icon.pdf-type { background: #FFEBEE; }
        .file-icon.code-type { background: #E3F2FD; }
        .file-icon.txt-type { background: #F3E5F5; }
        .file-icon.other-type { background: #ECEFF1; }
        .file-details { flex: 1; min-width: 0; }
        .file-name { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--main-text); }
        .file-size { font-size: 11px; color: var(--timestamp-color); margin-top: 2px; }

        /* Image thumbnail in message */
        .file-thumb-wrapper { margin-top: 8px; max-width: 360px; }
        .file-thumb { border-radius: 8px; overflow: hidden; border: 1px solid var(--border-color); cursor: pointer; transition: all 0.15s ease; }
        .file-thumb img { display: block; max-width: 100%; max-height: 300px; object-fit: contain; }
        .file-thumb:hover { box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12); transform: translateY(-1px); }
        .file-thumb-caption { padding: 6px 2px 0; font-size: 12px; color: var(--timestamp-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .file-thumb-caption .caption-name { color: var(--main-text); font-weight: 500; }
        .file-thumb-caption .caption-meta { margin-left: 4px; }

        /* File preview modal */
        .file-modal-overlay { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0, 0, 0, 0.85); z-index: 1000; align-items: center; justify-content: center; backdrop-filter: blur(4px); animation: fadeIn 0.2s ease; }
        .file-modal-overlay.active { display: flex; }
        @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
        @keyframes modalSlideIn { from { opacity: 0; transform: scale(0.95) translateY(10px); } to { opacity: 1; transform: scale(1) translateY(0); } }
        .file-modal { position: relative; max-width: 90vw; max-height: 90vh; background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5); display: flex; flex-direction: column; animation: modalSlideIn 0.25s ease; }
        .file-modal-header { display: flex; align-items: center; justify-content: space-between; padding: 12px 16px; border-bottom: 1px solid var(--border-color); background: #FAFAFA; gap: 12px; }
        .file-modal-title { font-weight: 700; font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; }
        .file-modal-size { font-size: 12px; color: var(--timestamp-color); white-space: nowrap; }
        .file-modal-actions { display: flex; gap: 8px; align-items: center; }
        .file-modal-btn { background: none; border: 1px solid var(--border-color); cursor: pointer; padding: 6px 12px; border-radius: 6px; font-size: 13px; color: #555; display: flex; align-items: center; gap: 4px; transition: all 0.15s; }
        .file-modal-btn:hover { background: #f0f0f0; color: #333; }
        .file-modal-close { background: none; border: none; cursor: pointer; padding: 6px; border-radius: 6px; font-size: 20px; color: #999; line-height: 1; transition: all 0.15s; }
        .file-modal-close:hover { background: #eee; color: #333; }
        .file-modal-body { padding: 0; overflow: auto; display: flex; align-items: center; justify-content: center; min-height: 200px; background: #FAFAFA; }
        .file-modal-body img { max-width: 100%; max-height: 80vh; object-fit: contain; }
        .file-modal-body video, .file-modal-body audio { max-width: 100%; max-height: 80vh; outline: none; }
        .file-modal-body iframe { width: 80vw; height: 80vh; border: none; }
        .file-modal-info { padding: 40px; text-align: center; }
        .file-modal-info .file-icon-large { font-size: 56px; margin-bottom: 16px; }
        .file-modal-info .file-name-large { font-size: 18px; font-weight: 700; margin-bottom: 8px; word-break: break-all; }
        .file-modal-info .file-meta { font-size: 13px; color: var(--timestamp-color); margin-bottom: 20px; }
        .file-modal-info .file-download-btn { display: inline-flex; align-items: center; gap: 6px; padding: 10px 24px; background: var(--accent-color); color: white; text-decoration: none; border-radius: 8px; font-weight: 700; font-size: 14px; transition: all 0.15s; border: none; cursor: pointer; }
        .file-modal-info .file-download-btn:hover { background: var(--accent-hover); transform: translateY(-1px); box-shadow: 0 4px 12px rgba(18, 100, 163, 0.3); }
        .file-unavailable { color: var(--timestamp-color); font-size: 14px; padding: 20px; }

        /* Thread reply indicator */
        .thread-indicator { display: inline-flex; align-items: center; gap: 6px; margin-top: 6px; font-size: 13px; color: var(--accent-color); cursor: pointer; padding: 4px 8px; border-radius: 6px; font-weight: 600; transition: background 0.1s; }
        .thread-indicator:hover { background: rgba(18, 100, 163, 0.08); text-decoration: none; }
        .thread-indicator svg { width: 16px; height: 16px; flex-shrink: 0; }

        /* Thread side panel */
        .thread-panel { width: 0; min-width: 0; background: white; border-left: 1px solid var(--border-color); display: flex; flex-direction: column; overflow: hidden; transition: width 0.25s ease, min-width 0.25s ease; flex-shrink: 0; }
        .thread-panel.open { width: 400px; min-width: 400px; }
        .thread-panel-header { padding: 12px 16px; border-bottom: 1px solid var(--border-color); display: flex; align-items: center; justify-content: space-between; flex-shrink: 0; }
        .thread-panel-header h3 { font-size: 16px; font-weight: 700; }
        .thread-panel-close { background: none; border: none; cursor: pointer; padding: 4px 8px; border-radius: 6px; font-size: 18px; color: #666; transition: all 0.1s; }
        .thread-panel-close:hover { background: var(--hover-bg); color: #333; }
        .thread-panel-messages { flex: 1; overflow-y: auto; padding: 12px 16px; }
        .thread-panel-messages .message { padding: 8px 6px; cursor: default; }
        .thread-panel-messages .message:first-child { padding-bottom: 12px; margin-bottom: 8px; border-bottom: 1px solid var(--border-color); }
        .thread-panel-messages .avatar { width: 32px; height: 32px; font-size: 13px; }
        .thread-panel-messages .user-name { font-size: 14px; }
        .thread-panel-messages .message-text { font-size: 14px; }
        .thread-panel-loading { display: flex; align-items: center; justify-content: center; padding: 24px; color: var(--timestamp-color); gap: 8px; }
        .thread-panel-empty { text-align: center; padding: 24px; color: var(--timestamp-color); font-size: 14px; }

        /* Smooth transitions */
        .channel-item { transition: background 0.1s ease; }
        .message { transition: background 0.1s ease; }
        .search-btn { transition: background 0.15s ease; }
        .back-btn { transition: background 0.1s ease; }
    </style>
</head>
<body>
    <div class="app-container">
        <aside class="sidebar">
            <div class="sidebar-header">
                <div class="workspace-name">
                    <svg viewBox="0 0 24 24" fill="currentColor"><path d="M5.042 15.165a2.528 2.528 0 0 1-2.52 2.523A2.528 2.528 0 0 1 0 15.165a2.527 2.527 0 0 1 2.522-2.52h2.52v2.52zM6.313 15.165a2.527 2.527 0 0 1 2.521-2.52 2.527 2.527 0 0 1 2.521 2.52v6.313A2.528 2.528 0 0 1 8.834 24a2.528 2.528 0 0 1-2.521-2.522v-6.313zM8.834 5.042a2.528 2.528 0 0 1-2.521-2.52A2.528 2.528 0 0 1 8.834 0a2.528 2.528 0 0 1 2.521 2.522v2.52H8.834zM8.834 6.313a2.528 2.528 0 0 1 2.521 2.521 2.528 2.528 0 0 1-2.521 2.521H2.522A2.528 2.528 0 0 1 0 8.834a2.528 2.528 0 0 1 2.522-2.521h6.312zM18.956 8.834a2.528 2.528 0 0 1 2.522-2.521A2.528 2.528 0 0 1 24 8.834a2.528 2.528 0 0 1-2.522 2.521h-2.522V8.834zM17.688 8.834a2.528 2.528 0 0 1-2.523 2.521 2.527 2.527 0 0 1-2.52-2.521V2.522A2.527 2.527 0 0 1 15.165 0a2.528 2.528 0 0 1 2.523 2.522v6.312zM15.165 18.956a2.528 2.528 0 0 1 2.523 2.522A2.528 2.528 0 0 1 15.165 24a2.527 2.527 0 0 1-2.52-2.522v-2.522h2.52zM15.165 17.688a2.527 2.527 0 0 1-2.52-2.523 2.526 2.526 0 0 1 2.52-2.52h6.313A2.527 2.527 0 0 1 24 15.165a2.528 2.528 0 0 1-2.522 2.523h-6.313z"/></svg>
                    Slack Archive
                </div>
                <a href="/setup" class="settings-link" title="Change data path">⚙️</a>
            </div>
            <div class="sidebar-search">
                <input type="text" class="search-box" id="searchInput" placeholder="Search messages..." autofocus>
            </div>
            <div class="sidebar-section">
                <div class="section-title">Channels & Conversations</div>
                <div class="channel-list" id="channelList"></div>
            </div>
            <div class="filters-section">
                <div class="filter-group">
                    <label class="filter-label">Sender</label>
                    <select class="filter-select" id="userFilter">
                        <option value="">All Users</option>
                        __USER_OPTIONS__
                    </select>
                </div>
                <div class="filter-group">
                    <label class="filter-label">From</label>
                    <input type="date" class="filter-input" id="dateFrom">
                </div>
                <div class="filter-group">
                    <label class="filter-label">To</label>
                    <input type="date" class="filter-input" id="dateTo">
                </div>
                <button class="search-btn" onclick="performSearch()">Search</button>
            </div>
            <div class="sidebar-footer">v__VERSION__ &middot; __AUTHOR__</div>
        </aside>
        <main class="main-content">
            <header class="main-header">
                <div class="header-left">
                    <button class="back-btn" id="backBtn" onclick="goBack()">
                        <svg viewBox="0 0 24 24" fill="currentColor"><path d="M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z"/></svg>
                    </button>
                    <div>
                        <h1 class="header-title" id="headerTitle">Search Results</h1>
                        <div class="header-subtitle" id="headerSubtitle"></div>
                    </div>
                </div>
                <div class="header-right">
                    <span class="result-count" id="resultCount"></span>
                    <select class="date-selector" id="dateSelector" style="display: none;" onchange="loadConversationDate()"></select>
                </div>
            </header>
            <div class="messages-container" id="messagesContainer">
                <div class="empty-state" id="emptyState">
                    <svg viewBox="0 0 24 24" fill="currentColor"><path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z"/></svg>
                    <h3>Start searching or browse conversations</h3>
                    <p>Enter keywords to search messages, or click a channel on the left to browse</p>
                </div>
                <div class="loading" id="loadingState" style="display: none;">
                    <div class="loading-spinner"></div>
                    <span>Loading...</span>
                </div>
                <div id="messagesList"></div>
            </div>
        </main>
        <!-- Thread Panel -->
        <aside class="thread-panel" id="threadPanel">
            <div class="thread-panel-header">
                <h3>Thread</h3>
                <button class="thread-panel-close" onclick="closeThreadPanel()" title="Close">&times;</button>
            </div>
            <div class="thread-panel-messages" id="threadMessages"></div>
        </aside>
    </div>

    <!-- File Preview Modal -->
    <div class="file-modal-overlay" id="fileModal" onclick="if(event.target===this)closeFilePreview()">
        <div class="file-modal">
            <div class="file-modal-header">
                <span class="file-modal-title" id="fileModalTitle"></span>
                <span class="file-modal-size" id="fileModalSize"></span>
                <div class="file-modal-actions">
                    <a class="file-modal-btn" id="fileModalDownload" href="#" download style="display:none; text-decoration:none;">&#x2B73; Download</a>
                    <button class="file-modal-close" onclick="closeFilePreview()" title="Close (Esc)">&times;</button>
                </div>
            </div>
            <div class="file-modal-body" id="fileModalBody"></div>
        </div>
    </div>

    <script>
        let currentMode = 'search';
        let currentChannel = null;
        let currentQuery = '';
        let allChannels = [];
        let conversationDates = [];

        document.addEventListener('DOMContentLoaded', function() {
            loadChannels();
            document.getElementById('searchInput').addEventListener('keypress', function(e) {
                if (e.key === 'Enter') performSearch();
            });
        });

        async function loadChannels() {
            try {
                const response = await fetch('/channels');
                allChannels = await response.json();
                const channelList = document.getElementById('channelList');
                channelList.innerHTML = allChannels.map(channel => 
                    `<div class="channel-item" data-channel="${channel.id}" onclick="openConversation('${channel.id}')">
                        <span class="channel-icon">${getChannelIcon(channel)}</span>
                        <span class="channel-name">${channel.name || channel.id}</span>
                    </div>`
                ).join('');
            } catch (error) { console.error('Error loading channels:', error); }
        }

        function getChannelIcon(channel) {
            if (channel.type === 'dm') return '💬';
            if (channel.type === 'mpim') return '👥';
            if (channel.is_private) return '🔒';
            return '#';
        }

        function setActiveChannel(channelId) {
            document.querySelectorAll('.channel-item').forEach(item => {
                item.classList.remove('active');
                if (item.dataset.channel === channelId) item.classList.add('active');
            });
        }

        async function openConversation(channelId) {
            currentMode = 'conversation';
            currentChannel = channelId;
            setActiveChannel(channelId);
            const channel = allChannels.find(c => c.id === channelId);
            document.getElementById('headerTitle').textContent = channel ? channel.name : channelId;
            document.getElementById('headerSubtitle').textContent = '';
            document.getElementById('backBtn').style.display = 'flex';
            document.getElementById('resultCount').textContent = '';
            document.getElementById('emptyState').style.display = 'none';
            document.getElementById('loadingState').style.display = 'flex';
            document.getElementById('messagesList').innerHTML = '';
            try {
                const response = await fetch(`/conversation/${encodeURIComponent(channelId)}`);
                const data = await response.json();
                document.getElementById('loadingState').style.display = 'none';
                conversationDates = data.dates;
                if (conversationDates.length > 0) {
                    const dateSelector = document.getElementById('dateSelector');
                    dateSelector.innerHTML = '<option value="">All Dates</option>' + conversationDates.map(d => `<option value="${d}">${d}</option>`).join('');
                    dateSelector.style.display = 'inline-block';
                }
                document.getElementById('resultCount').textContent = `${data.count} messages`;
                if (data.messages.length === 0) {
                    document.getElementById('emptyState').innerHTML = '<h3>No messages</h3><p>This conversation has no messages</p>';
                    document.getElementById('emptyState').style.display = 'flex';
                } else {
                    displayConversationMessages(data.messages);
                    const container = document.getElementById('messagesContainer');
                    container.scrollTop = container.scrollHeight;
                }
            } catch (error) {
                console.error('Error loading conversation:', error);
                document.getElementById('loadingState').style.display = 'none';
            }
        }

        async function loadConversationDate() {
            const date = document.getElementById('dateSelector').value;
            document.getElementById('loadingState').style.display = 'flex';
            document.getElementById('messagesList').innerHTML = '';
            try {
                let url = `/conversation/${encodeURIComponent(currentChannel)}`;
                if (date) url += `?date=${date}`;
                const response = await fetch(url);
                const data = await response.json();
                document.getElementById('loadingState').style.display = 'none';
                document.getElementById('resultCount').textContent = `${data.count} messages`;
                if (data.messages.length === 0) {
                    document.getElementById('messagesList').innerHTML = '<div class="empty-state"><h3>No messages</h3><p>No messages on selected date</p></div>';
                } else {
                    displayConversationMessages(data.messages);
                }
            } catch (error) {
                console.error('Error loading conversation:', error);
                document.getElementById('loadingState').style.display = 'none';
            }
        }

        async function viewContext(channel, timestamp) {
            currentMode = 'context';
            currentChannel = channel;
            setActiveChannel(channel);
            const channelInfo = allChannels.find(c => c.id === channel);
            document.getElementById('headerTitle').textContent = channelInfo ? channelInfo.name : channel;
            document.getElementById('headerSubtitle').textContent = 'Context View';
            document.getElementById('backBtn').style.display = 'flex';
            document.getElementById('resultCount').textContent = '';
            document.getElementById('dateSelector').style.display = 'none';
            document.getElementById('emptyState').style.display = 'none';
            document.getElementById('loadingState').style.display = 'flex';
            document.getElementById('messagesList').innerHTML = '';
            try {
                const response = await fetch(`/context/${encodeURIComponent(channel)}/${timestamp}?context=20`);
                const data = await response.json();
                document.getElementById('loadingState').style.display = 'none';
                if (data.messages.length === 0) {
                    document.getElementById('emptyState').innerHTML = '<h3>Cannot load context</h3><p>Related messages not found</p>';
                    document.getElementById('emptyState').style.display = 'flex';
                } else {
                    displayContextMessages(data.messages);
                    setTimeout(() => {
                        const target = document.querySelector('.message.target');
                        if (target) target.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    }, 100);
                }
            } catch (error) {
                console.error('Error loading context:', error);
                document.getElementById('loadingState').style.display = 'none';
            }
        }

        function goBack() {
            if (currentMode === 'context') {
                currentMode = 'search';
                document.getElementById('backBtn').style.display = 'none';
                document.getElementById('headerTitle').textContent = 'Search Results';
                document.getElementById('headerSubtitle').textContent = '';
                document.getElementById('dateSelector').style.display = 'none';
                setActiveChannel(null);
                if (currentQuery) performSearch();
            } else {
                currentMode = 'search';
                currentChannel = null;
                document.getElementById('backBtn').style.display = 'none';
                document.getElementById('headerTitle').textContent = 'Search Results';
                document.getElementById('headerSubtitle').textContent = '';
                document.getElementById('resultCount').textContent = '';
                document.getElementById('dateSelector').style.display = 'none';
                document.getElementById('messagesList').innerHTML = '';
                document.getElementById('emptyState').style.display = 'flex';
                document.getElementById('emptyState').innerHTML = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z"/></svg><h3>Start searching or browse conversations</h3><p>Enter keywords to search messages, or click a channel on the left to browse</p>';
                setActiveChannel(null);
            }
        }

        async function performSearch() {
            currentMode = 'search';
            currentChannel = null;
            const query = document.getElementById('searchInput').value;
            currentQuery = query;
            const userFilter = document.getElementById('userFilter').value;
            const dateFrom = document.getElementById('dateFrom').value;
            const dateTo = document.getElementById('dateTo').value;
            document.getElementById('headerTitle').textContent = query ? `Search: "${query}"` : 'All Messages';
            document.getElementById('headerSubtitle').textContent = '';
            document.getElementById('backBtn').style.display = 'none';
            document.getElementById('dateSelector').style.display = 'none';
            setActiveChannel(null);
            document.getElementById('emptyState').style.display = 'none';
            document.getElementById('loadingState').style.display = 'flex';
            document.getElementById('messagesList').innerHTML = '';
            try {
                const params = new URLSearchParams();
                if (query) params.append('q', query);
                if (userFilter) params.append('user', userFilter);
                if (dateFrom) params.append('date_from', dateFrom);
                if (dateTo) params.append('date_to', dateTo);
                const response = await fetch('/search?' + params.toString());
                const data = await response.json();
                document.getElementById('loadingState').style.display = 'none';
                document.getElementById('resultCount').textContent = `Found ${data.count} messages`;
                if (data.results.length === 0) {
                    document.getElementById('emptyState').innerHTML = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"/></svg><h3>No results found</h3><p>Try different keywords or filters</p>';
                    document.getElementById('emptyState').style.display = 'flex';
                } else {
                    displaySearchMessages(data.results, query);
                }
            } catch (error) {
                console.error('Search error:', error);
                document.getElementById('loadingState').style.display = 'none';
                document.getElementById('emptyState').innerHTML = '<h3>Search Error</h3><p>' + error.message + '</p>';
                document.getElementById('emptyState').style.display = 'flex';
            }
        }

        function displaySearchMessages(messages, query) {
            const container = document.getElementById('messagesList');
            container.innerHTML = messages.map(msg => createSearchMessageHtml(msg, query)).join('');
        }

        function createSearchMessageHtml(msg, query) {
            let text = msg.text;
            if (query) {
                const regex = new RegExp(`(${escapeRegex(query)})`, 'gi');
                text = text.replace(regex, '<span class="highlight">$1</span>');
            }
            return createMessageHtml(msg, text, true);
        }

        function displayConversationMessages(messages) {
            const container = document.getElementById('messagesList');
            let html = '';
            let lastDate = '';
            for (const msg of messages) {
                if (msg.date !== lastDate) {
                    html += `<div class="date-divider"><div class="date-divider-line"></div><div class="date-divider-text">${msg.date}</div><div class="date-divider-line"></div></div>`;
                    lastDate = msg.date;
                }
                html += createMessageHtml(msg, msg.text, false);
            }
            container.innerHTML = html;
        }

        function displayContextMessages(messages) {
            const container = document.getElementById('messagesList');
            let html = '';
            let lastDate = '';
            for (const msg of messages) {
                if (msg.date !== lastDate) {
                    html += `<div class="date-divider"><div class="date-divider-line"></div><div class="date-divider-text">${msg.date}</div><div class="date-divider-line"></div></div>`;
                    lastDate = msg.date;
                }
                html += createMessageHtml(msg, msg.text, false, msg.is_target);
            }
            container.innerHTML = html;
        }

        function getFileCategory(file) {
            const type = (file.type || '').toLowerCase();
            const mime = (file.mimetype || '').toLowerCase();
            const name = (file.name || '').toLowerCase();
            if (['png','jpg','jpeg','gif','webp','svg','bmp','ico','tiff'].includes(type) || mime.startsWith('image/')) return 'image';
            if (['mp4','webm','mov','avi','mkv','m4v'].includes(type) || mime.startsWith('video/')) return 'video';
            if (['mp3','wav','ogg','flac','aac','m4a','wma'].includes(type) || mime.startsWith('audio/')) return 'audio';
            if (type === 'pdf' || mime === 'application/pdf') return 'pdf';
            if (['js','ts','py','rb','go','java','c','cpp','h','css','html','xml','json','yaml','yml','sh','bash','sql','rs','swift','kt','php','jsx','tsx','vue','scss','less','md','markdown'].includes(type) || name.endsWith('.py') || name.endsWith('.js')) return 'code';
            if (['txt','text','log','csv','tsv'].includes(type) || mime.startsWith('text/')) return 'text';
            return 'other';
        }

        function getFileIcon(file) {
            const cat = getFileCategory(file);
            const icons = { image: '&#x1F5BC;', video: '&#x1F3AC;', audio: '&#x1F3B5;', pdf: '&#x1F4C4;', code: '&#x1F4BB;', text: '&#x1F4DD;', other: '&#x1F4CE;' };
            return icons[cat] || icons.other;
        }

        function getFileCssClass(file) {
            const cat = getFileCategory(file);
            const cls = { image: 'img-type', video: 'vid-type', audio: 'aud-type', pdf: 'pdf-type', code: 'code-type', text: 'txt-type', other: 'other-type' };
            return cls[cat] || cls.other;
        }

        const _fileStore = [];
        function escapeHtml(str) { const d = document.createElement('div'); d.textContent = str || ''; return d.innerHTML; }

        function buildFileHtml(file) {
            const fileIdx = _fileStore.length;
            _fileStore.push(file);
            const fileUrl = file.local_url || file.url || '';
            const cat = getFileCategory(file);
            const safeName = escapeHtml(file.name);
            const metaParts = [file.size_str, file.type ? file.type.toUpperCase() : ''].filter(Boolean).join(' &middot; ');
            // Image: show thumbnail with caption below, no separate card
            if (cat === 'image' && fileUrl) {
                return `<div class="file-thumb-wrapper" onclick="event.stopPropagation(); openFilePreview(_fileStore[${fileIdx}])">
                    <div class="file-thumb">
                        <img src="${escapeHtml(fileUrl)}" alt="${safeName}" onerror="this.closest('.file-thumb-wrapper').style.display='none'" loading="lazy">
                    </div>
                    <div class="file-thumb-caption"><span class="caption-name">${safeName}</span>${metaParts ? `<span class="caption-meta">${metaParts}</span>` : ''}</div>
                </div>`;
            }
            // Non-image: file info card
            return `<div class="file-item" onclick="event.stopPropagation(); openFilePreview(_fileStore[${fileIdx}])">
                <div class="file-icon ${getFileCssClass(file)}">${getFileIcon(file)}</div>
                <div class="file-details">
                    <div class="file-name" title="${safeName}">${safeName}</div>
                    ${metaParts ? `<div class="file-size">${metaParts}</div>` : ''}
                </div>
            </div>`;
        }

        function openFilePreview(fileData) {
            const modal = document.getElementById('fileModal');
            const body = document.getElementById('fileModalBody');
            const title = document.getElementById('fileModalTitle');
            const sizeEl = document.getElementById('fileModalSize');
            const dl = document.getElementById('fileModalDownload');
            const fileUrl = fileData.local_url || fileData.url || '';
            const cat = getFileCategory(fileData);
            const safeName = escapeHtml(fileData.name);
            const safeTitle = escapeHtml(fileData.title || fileData.name);

            title.textContent = fileData.title || fileData.name;
            sizeEl.textContent = fileData.size_str || '';

            if (fileUrl) {
                dl.href = fileUrl;
                dl.download = fileData.name;
                dl.style.display = 'inline-flex';
            } else {
                dl.style.display = 'none';
            }

            body.innerHTML = '';
            if (cat === 'image' && fileUrl) {
                const img = document.createElement('img');
                img.src = fileUrl;
                img.alt = fileData.name;
                img.onerror = function() { body.innerHTML = '<div class="file-unavailable">Image could not be loaded</div>'; };
                body.appendChild(img);
            } else if (cat === 'video' && fileUrl) {
                body.innerHTML = `<video controls autoplay><source src="${escapeHtml(fileUrl)}">Your browser does not support video playback.</video>`;
            } else if (cat === 'audio' && fileUrl) {
                body.innerHTML = `<div style="padding:40px;"><audio controls autoplay style="min-width:400px;"><source src="${escapeHtml(fileUrl)}">Your browser does not support audio playback.</audio></div>`;
            } else if (cat === 'pdf' && fileUrl) {
                body.innerHTML = `<iframe src="${escapeHtml(fileUrl)}" style="width:80vw;height:80vh;"></iframe>`;
            } else {
                const meta = [fileData.size_str, fileData.type ? fileData.type.toUpperCase() : ''].filter(Boolean).join(' &middot; ');
                body.innerHTML = `<div class="file-modal-info">
                    <div class="file-icon-large">${getFileIcon(fileData)}</div>
                    <div class="file-name-large">${safeName}</div>
                    <div class="file-meta">${meta}</div>
                    ${fileUrl ? `<a class="file-download-btn" href="${escapeHtml(fileUrl)}" download="${safeName}">&#x2B73; Download File</a>` : '<div class="file-unavailable">File not available locally</div>'}
                </div>`;
            }

            modal.classList.add('active');
        }

        function closeFilePreview() {
            const modal = document.getElementById('fileModal');
            modal.classList.remove('active');
            // Stop any playing media
            const video = modal.querySelector('video');
            const audio = modal.querySelector('audio');
            if (video) video.pause();
            if (audio) audio.pause();
            document.getElementById('fileModalBody').innerHTML = '';
        }

        async function openThread(channel, threadTs) {
            const panel = document.getElementById('threadPanel');
            const container = document.getElementById('threadMessages');
            panel.classList.add('open');
            container.innerHTML = '<div class="thread-panel-loading"><div class="loading-spinner"></div> Loading thread...</div>';
            try {
                const response = await fetch(`/thread/${encodeURIComponent(channel)}/${threadTs}`);
                const data = await response.json();
                if (data.messages.length === 0) {
                    container.innerHTML = '<div class="thread-panel-empty">No replies found</div>';
                } else {
                    container.innerHTML = data.messages.map(msg => createThreadMessageHtml(msg)).join('');
                }
            } catch (error) {
                console.error('Error loading thread:', error);
                container.innerHTML = '<div class="thread-panel-empty">Error loading thread</div>';
            }
        }

        function createThreadMessageHtml(msg) {
            const filesHtml = msg.files && msg.files.length > 0 ? `<div class="message-files">${msg.files.map(f => buildFileHtml(f)).join('')}</div>` : '';
            const reactionsHtml = msg.reactions && msg.reactions.length > 0 ? `<div class="message-reactions">${msg.reactions.map(r => `<div class="reaction"><span>${getEmojiForReaction(r.name)}</span><span>${r.count}</span></div>`).join('')}</div>` : '';
            const initials = getInitials(msg.user_name);
            const avatarBg = getAvatarColor(msg.user_name);
            const avatarHtml = msg.user_avatar ? `<img src="${msg.user_avatar}" alt="${msg.user_name}" onerror="this.style.display='none';this.parentElement.textContent='${initials}'">` : initials;
            return `<div class="message">
                <div class="avatar" style="background:${avatarBg}">${avatarHtml}</div>
                <div class="message-content">
                    <div class="message-header">
                        <span class="user-name">${msg.user_name}</span>
                        <span class="timestamp" title="${msg.datetime}">${msg.time || msg.datetime}</span>
                    </div>
                    <div class="message-text">${msg.text}</div>
                    ${filesHtml}
                    ${reactionsHtml}
                </div>
            </div>`;
        }

        function closeThreadPanel() {
            document.getElementById('threadPanel').classList.remove('open');
        }

        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                if (document.getElementById('fileModal').classList.contains('active')) {
                    closeFilePreview();
                } else if (document.getElementById('threadPanel').classList.contains('open')) {
                    closeThreadPanel();
                }
            }
        });

        function createMessageHtml(msg, text, showChannel, isTarget = false) {
            const filesHtml = msg.files && msg.files.length > 0 ? `<div class="message-files">${msg.files.map(f => buildFileHtml(f)).join('')}</div>` : '';
            const reactionsHtml = msg.reactions && msg.reactions.length > 0 ? `<div class="message-reactions">${msg.reactions.map(r => `<div class="reaction"><span>${getEmojiForReaction(r.name)}</span><span>${r.count}</span></div>`).join('')}</div>` : '';
            const initials = getInitials(msg.user_name);
            const avatarBg = getAvatarColor(msg.user_name);
            const avatarHtml = msg.user_avatar ? `<img src="${msg.user_avatar}" alt="${msg.user_name}" onerror="this.style.display='none';this.parentElement.textContent='${initials}'">` : initials;
            const channelBadge = showChannel ? `<span class="channel-badge" onclick="event.stopPropagation(); openConversation('${msg.channel}')">#${msg.channel}</span>` : '';
            const contextLink = showChannel ? `<span class="view-context" onclick="event.stopPropagation(); viewContext('${msg.channel}', '${msg.timestamp}')">View Context</span>` : '';
            const threadHtml = msg.reply_count > 0 ? `<div class="thread-indicator" onclick="event.stopPropagation(); openThread('${msg.channel}', '${msg.thread_ts || msg.timestamp}')"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>${msg.reply_count} ${msg.reply_count === 1 ? 'reply' : 'replies'}</div>` : '';
            return `<div class="message ${isTarget ? 'target' : ''} ${showChannel ? 'clickable' : ''}" onclick="${showChannel ? `viewContext('${msg.channel}', '${msg.timestamp}')` : ''}">
                <div class="avatar" style="background:${avatarBg}">${avatarHtml}</div>
                <div class="message-content">
                    <div class="message-header">
                        <span class="user-name">${msg.user_name}</span>
                        ${channelBadge}
                        <span class="timestamp" title="${msg.datetime}">${msg.time || msg.datetime}</span>
                        ${contextLink}
                    </div>
                    <div class="message-text">${text}</div>
                    ${filesHtml}
                    ${reactionsHtml}
                    ${threadHtml}
                </div>
            </div>`;
        }

        function getInitials(name) { return name ? name.split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase() : '?'; }
        const avatarColors = ['#E91E63','#9C27B0','#673AB7','#3F51B5','#2196F3','#00BCD4','#009688','#4CAF50','#FF9800','#FF5722','#795548','#607D8B'];
        function getAvatarColor(name) { let hash = 0; for (let i = 0; i < (name||'').length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash); return avatarColors[Math.abs(hash) % avatarColors.length]; }
        function escapeRegex(string) { return string.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&'); }
        function getEmojiForReaction(name) {
            const map = {'+1':'👍','-1':'👎','heart':'❤️','clap':'👏','smile':'😊','laughing':'😂','thinking_face':'🤔','eyes':'👀','fire':'🔥','tada':'🎉','rocket':'🚀','white_check_mark':'✅','x':'❌','pray':'🙏'};
            return map[name] || `:${name}:`;
        }
    </script>
</body>
</html>'''

# ============================================================
# Data Loading Functions
# ============================================================

def get_slack_dump_path():
    return SLACK_DUMP_PATH

def set_slack_dump_path(path):
    global SLACK_DUMP_PATH, cache_version
    SLACK_DUMP_PATH = Path(path) if path else None
    cache_version += 1
    load_users.cache_clear()
    load_channels.cache_clear()
    load_dms.cache_clear()
    load_mpims.cache_clear()

def validate_slack_dump_path(path):
    if not path:
        return False, "Please enter a path"
    p = Path(path)
    if not p.exists():
        return False, "Path does not exist"
    if not p.is_dir():
        return False, "Path is not a directory"
    if not (p / 'users.json').exists():
        return False, "users.json not found"
    has_conversations = False
    for item in p.iterdir():
        if item.is_dir() and not item.name.startswith('__'):
            if list(item.glob('*.json')):
                has_conversations = True
                break
    if not has_conversations:
        return False, "No conversation folders found"
    return True, "Validation successful"

def load_json_file(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return []

@lru_cache(maxsize=1)
def load_users():
    if not SLACK_DUMP_PATH:
        return {}
    users_file = SLACK_DUMP_PATH / 'users.json'
    users_list = load_json_file(users_file)
    users_dict = {}
    for user in users_list:
        user_id = user.get('id', '')
        profile = user.get('profile', {})
        users_dict[user_id] = {
            'id': user_id,
            'name': user.get('name', 'unknown'),
            'real_name': user.get('real_name', profile.get('real_name', 'Unknown')),
            'display_name': profile.get('display_name', ''),
            'avatar': profile.get('image_72', ''),
            'deleted': user.get('deleted', False)
        }
    return users_dict

@lru_cache(maxsize=1)
def load_channels():
    if not SLACK_DUMP_PATH or not (SLACK_DUMP_PATH / 'channels.json').exists():
        return {}
    channels_list = load_json_file(SLACK_DUMP_PATH / 'channels.json')
    return {c.get('id', ''): {'id': c.get('id', ''), 'name': c.get('name', 'unknown'), 'is_archived': c.get('is_archived', False), 'is_private': c.get('is_private', False)} for c in channels_list}

@lru_cache(maxsize=1)
def load_dms():
    if not SLACK_DUMP_PATH or not (SLACK_DUMP_PATH / 'dms.json').exists():
        return []
    return load_json_file(SLACK_DUMP_PATH / 'dms.json')

@lru_cache(maxsize=1)
def load_mpims():
    if not SLACK_DUMP_PATH or not (SLACK_DUMP_PATH / 'mpims.json').exists():
        return []
    return load_json_file(SLACK_DUMP_PATH / 'mpims.json')

def get_all_conversations():
    conversations = []
    users = load_users()
    for cid, c in load_channels().items():
        conversations.append({'id': c['name'], 'name': f"#{c['name']}", 'type': 'channel', 'is_archived': c['is_archived'], 'is_private': c['is_private']})
    for dm in load_dms():
        dm_id = dm.get('id', '')
        members = dm.get('members', [])
        other_users = [users.get(m, {}).get('real_name', m) for m in members if m != 'USLACKBOT']
        conversations.append({'id': dm_id, 'name': ', '.join(other_users) if other_users else dm_id, 'type': 'dm', 'is_archived': False, 'is_private': True})
    for mpim in load_mpims():
        mpim_name = mpim.get('name', mpim.get('id', ''))
        members = mpim.get('members', [])
        member_names = [users.get(m, {}).get('real_name', m) for m in members]
        conversations.append({'id': mpim_name, 'name': ', '.join(member_names) if member_names else mpim_name, 'type': 'mpim', 'is_archived': False, 'is_private': True})
    return conversations

def get_message_folders():
    if not SLACK_DUMP_PATH:
        return []
    folders = []
    for item in SLACK_DUMP_PATH.iterdir():
        if item.is_dir() and not item.name.startswith('__'):
            if list(item.glob('*.json')):
                folders.append(item.name)
    return sorted(folders)

def parse_timestamp(ts):
    try:
        return datetime.fromtimestamp(float(ts))
    except:
        return None

def find_local_file(file_id, file_name, channel=''):
    """Try to find a locally stored file from the Slack dump."""
    if not SLACK_DUMP_PATH:
        return None
    candidates = []
    if channel:
        candidates.append(SLACK_DUMP_PATH / channel / 'attachments' / file_name)
        candidates.append(SLACK_DUMP_PATH / channel / file_name)
    if file_id:
        candidates.append(SLACK_DUMP_PATH / '__uploads' / file_id / file_name)
        for d in ['files', 'attachments', '__uploads']:
            p = SLACK_DUMP_PATH / d
            if p.is_dir():
                candidates.append(p / f'{file_id}_{file_name}')
                candidates.append(p / file_name)
    for path in candidates:
        try:
            if path.exists() and path.is_file():
                return path
        except (OSError, ValueError):
            continue
    return None

def format_file_size(size_bytes):
    """Format file size in human-readable form."""
    if not size_bytes:
        return ''
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f'{size_bytes:.1f} {unit}' if unit != 'B' else f'{size_bytes} {unit}'
        size_bytes /= 1024
    return f'{size_bytes:.1f} TB'

def format_message_text(text, users):
    if not text:
        return ''
    def replace_mention(match):
        user = users.get(match.group(1), {})
        return f"@{user.get('display_name') or user.get('real_name') or match.group(1)}"
    text = re.sub(r'<@([A-Z0-9]+)>', replace_mention, text)
    text = re.sub(r'<#[A-Z0-9]+\|([^>]+)>', r'#\1', text)
    text = re.sub(r'<(https?://[^|>]+)\|([^>]+)>', r'<a href="\1" target="_blank">\2</a>', text)
    text = re.sub(r'<(https?://[^>]+)>', r'<a href="\1" target="_blank">\1</a>', text)
    # Code blocks (triple backtick)
    text = re.sub(r'```([\s\S]*?)```', r'<pre><code>\1</code></pre>', text)
    # Inline code
    text = re.sub(r'`([^`\n]+)`', r'<code class="inline-code">\1</code>', text)
    # Bold
    text = re.sub(r'\*([^\*]+)\*', r'<strong>\1</strong>', text)
    # Italic
    text = re.sub(r'(?<!\w)_([^_]+)_(?!\w)', r'<em>\1</em>', text)
    # Strikethrough
    text = re.sub(r'~([^~]+)~', r'<del>\1</del>', text)
    text = text.replace('\n', '<br>')
    return text

def process_message(msg, folder, users):
    text = msg.get('text', '')
    user_id = msg.get('user', '')
    user_info = users.get(user_id, {})
    user_profile = msg.get('user_profile', {})
    ts = msg.get('ts', '')
    dt = parse_timestamp(ts)
    files = []
    for f in msg.get('files', []):
        file_id = f.get('id', '')
        file_name = f.get('name', 'file')
        file_type = f.get('filetype', '')
        file_mime = f.get('mimetype', mimetypes.guess_type(file_name)[0] or '')
        file_size = f.get('size', 0)
        file_url = f.get('url_private', '') or f.get('url_private_download', '')
        thumb_url = f.get('thumb_360', '') or f.get('thumb_480', '') or f.get('thumb_160', '') or f.get('thumb_80', '')
        local_path = find_local_file(file_id, file_name, folder)
        local_url = f'/serve-file/{local_path.relative_to(SLACK_DUMP_PATH)}' if local_path else ''
        files.append({
            'id': file_id, 'name': file_name, 'type': file_type, 'mimetype': file_mime,
            'size': file_size, 'size_str': format_file_size(file_size),
            'url': file_url, 'local_url': local_url, 'thumb': thumb_url,
            'title': f.get('title', file_name),
        })
    reactions = [{'name': r.get('name', ''), 'count': r.get('count', 0)} for r in msg.get('reactions', [])]
    return {
        'channel': folder, 'text': format_message_text(text, users), 'raw_text': text,
        'user_id': user_id, 'user_name': user_profile.get('real_name') or user_info.get('real_name', 'Unknown'),
        'user_avatar': user_profile.get('image_72') or user_info.get('avatar', ''),
        'timestamp': ts, 'datetime': dt.strftime('%Y-%m-%d %H:%M:%S') if dt else '',
        'date': dt.strftime('%Y-%m-%d') if dt else '', 'time': dt.strftime('%H:%M') if dt else '',
        'files': files, 'reactions': reactions, 'thread_ts': msg.get('thread_ts', ''),
        'reply_count': msg.get('reply_count', 0), 'subtype': msg.get('subtype', '')
    }

def search_messages(query='', channels=None, user_filter=None, date_from=None, date_to=None):
    results = []
    users = load_users()
    message_folders = get_message_folders()
    if channels:
        message_folders = [f for f in message_folders if f in channels]
    query_lower = query.lower() if query else ''
    for folder in message_folders:
        folder_path = SLACK_DUMP_PATH / folder
        for json_file in sorted(folder_path.glob('*.json'), reverse=True):
            try:
                file_date = datetime.strptime(json_file.stem, '%Y-%m-%d').date()
            except:
                continue
            if date_from and file_date < date_from:
                continue
            if date_to and file_date > date_to:
                continue
            for msg in load_json_file(json_file):
                if msg.get('type') != 'message':
                    continue
                if msg.get('subtype', '') in ['channel_join', 'channel_leave', 'channel_topic', 'channel_purpose']:
                    continue
                text = msg.get('text', '')
                user_id = msg.get('user', '')
                if user_filter and user_id != user_filter:
                    continue
                if query_lower and query_lower not in text.lower():
                    continue
                results.append(process_message(msg, folder, users))
    results.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
    return results

def get_conversation_messages(channel, date=None):
    results = []
    users = load_users()
    folder_path = SLACK_DUMP_PATH / channel
    if not folder_path.exists():
        return [], 0
    json_files = sorted(folder_path.glob('*.json'), reverse=True)
    if date:
        json_files = [f for f in json_files if f.stem == date]
    for json_file in json_files:
        for msg in reversed(load_json_file(json_file)):
            if msg.get('type') == 'message':
                results.append(process_message(msg, channel, users))
    results.sort(key=lambda x: x.get('timestamp', ''))
    return results, len(results)

def get_conversation_dates(channel):
    folder_path = SLACK_DUMP_PATH / channel
    if not folder_path.exists():
        return []
    return [f.stem for f in sorted(folder_path.glob('*.json'), reverse=True)]

def get_messages_around_timestamp(channel, timestamp, context=20):
    users = load_users()
    folder_path = SLACK_DUMP_PATH / channel
    if not folder_path.exists():
        return []
    all_messages = []
    for json_file in sorted(folder_path.glob('*.json')):
        for msg in load_json_file(json_file):
            if msg.get('type') == 'message':
                all_messages.append(msg)
    all_messages.sort(key=lambda x: float(x.get('ts', 0)))
    target_idx = None
    for i, msg in enumerate(all_messages):
        if msg.get('ts') == timestamp:
            target_idx = i
            break
    if target_idx is None:
        target_ts = float(timestamp)
        for i, msg in enumerate(all_messages):
            if float(msg.get('ts', 0)) >= target_ts:
                target_idx = i
                break
    if target_idx is None:
        target_idx = len(all_messages) - 1
    start_idx = max(0, target_idx - context)
    end_idx = min(len(all_messages), target_idx + context + 1)
    results = []
    for msg in all_messages[start_idx:end_idx]:
        result = process_message(msg, channel, users)
        result['is_target'] = msg.get('ts') == timestamp
        results.append(result)
    return results

def get_thread_messages(channel, thread_ts):
    """Get all messages in a thread (parent + replies)."""
    users = load_users()
    folder_path = SLACK_DUMP_PATH / channel
    if not folder_path.exists():
        return []
    all_messages = []
    for json_file in sorted(folder_path.glob('*.json')):
        for msg in load_json_file(json_file):
            if msg.get('type') != 'message':
                continue
            # Include parent message and all replies in this thread
            if msg.get('ts') == thread_ts or msg.get('thread_ts') == thread_ts:
                all_messages.append(msg)
    all_messages.sort(key=lambda x: float(x.get('ts', 0)))
    return [process_message(msg, channel, users) for msg in all_messages]

def is_configured():
    if not SLACK_DUMP_PATH:
        return False
    valid, _ = validate_slack_dump_path(SLACK_DUMP_PATH)
    return valid

# ============================================================
# Routes
# ============================================================

@app.route('/')
def index():
    if not is_configured():
        return redirect(url_for('setup'))
    users = load_users()
    user_list = sorted([u for u in users.values() if not u.get('deleted', False)], key=lambda x: x.get('real_name', '').lower())
    user_options = '\n'.join([f'<option value="{u["id"]}">{u["real_name"]}</option>' for u in user_list])
    html = INDEX_HTML.replace('__USER_OPTIONS__', user_options)
    html = html.replace('__VERSION__', __version__)
    html = html.replace('__AUTHOR__', __author__)
    return html

@app.route('/setup', methods=['GET', 'POST'])
def setup():
    error = None
    success = None
    current_path = str(SLACK_DUMP_PATH) if SLACK_DUMP_PATH else ''
    if request.method == 'POST':
        new_path = request.form.get('path', '').strip()
        valid, message = validate_slack_dump_path(new_path)
        if valid:
            set_slack_dump_path(new_path)
            return redirect(url_for('index'))
        else:
            error = message
    error_html = f'<div class="alert alert-error">❌ {error}</div>' if error else ''
    success_html = f'<div class="alert alert-success">✅ {success}</div>' if success else ''
    html = SETUP_HTML.replace('__ERROR_HTML__', error_html)
    html = html.replace('__SUCCESS_HTML__', success_html)
    html = html.replace('__CURRENT_PATH__', current_path)
    html = html.replace('__VERSION__', __version__)
    html = html.replace('__AUTHOR__', __author__)
    html = html.replace('__UPDATED__', __updated__)
    return html

@app.route('/search')
def search():
    if not is_configured():
        return jsonify({'error': 'Not configured'}), 400
    query = request.args.get('q', '')
    channels = request.args.getlist('channels')
    user_filter = request.args.get('user', '')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date() if date_from else None
    date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date() if date_to else None
    results = search_messages(query=query, channels=channels if channels else None, user_filter=user_filter if user_filter else None, date_from=date_from_obj, date_to=date_to_obj)
    return jsonify({'results': results, 'count': len(results), 'total': len(results), 'query': query})

@app.route('/conversation/<channel>')
def conversation(channel):
    if not is_configured():
        return jsonify({'error': 'Not configured'}), 400
    date = request.args.get('date', None)
    messages, count = get_conversation_messages(channel, date=date)
    dates = get_conversation_dates(channel)
    return jsonify({'messages': messages, 'count': count, 'channel': channel, 'dates': dates})

@app.route('/context/<channel>/<timestamp>')
def context(channel, timestamp):
    if not is_configured():
        return jsonify({'error': 'Not configured'}), 400
    context_size = int(request.args.get('context', 20))
    messages = get_messages_around_timestamp(channel, timestamp, context=context_size)
    return jsonify({'messages': messages, 'channel': channel, 'timestamp': timestamp})

@app.route('/channels')
def get_channels_api():
    if not is_configured():
        return jsonify({'error': 'Not configured'}), 400
    folders = get_message_folders()
    conversations = get_all_conversations()
    conv_lookup = {c['id']: c for c in conversations}
    result = []
    for folder in folders:
        conv_info = conv_lookup.get(folder, {})
        result.append({'id': folder, 'name': conv_info.get('name', folder), 'type': conv_info.get('type', 'unknown'), 'is_archived': conv_info.get('is_archived', False), 'is_private': conv_info.get('is_private', False)})
    return jsonify(result)

@app.route('/thread/<channel>/<thread_ts>')
def thread(channel, thread_ts):
    if not is_configured():
        return jsonify({'error': 'Not configured'}), 400
    messages = get_thread_messages(channel, thread_ts)
    return jsonify({'messages': messages, 'channel': channel, 'thread_ts': thread_ts, 'count': len(messages)})

@app.route('/serve-file/<path:filepath>')
def serve_file_route(filepath):
    """Serve a local file from the Slack dump directory."""
    if not SLACK_DUMP_PATH:
        return 'Not configured', 404
    file_path = (SLACK_DUMP_PATH / filepath).resolve()
    dump_resolved = SLACK_DUMP_PATH.resolve()
    if not str(file_path).startswith(str(dump_resolved)):
        return 'Access denied', 403
    if not file_path.exists():
        return 'File not found', 404
    return send_file(file_path)

@app.route('/users')
def get_users_api():
    if not is_configured():
        return jsonify({'error': 'Not configured'}), 400
    users = load_users()
    user_list = [u for u in users.values() if not u.get('deleted', False) and u.get('id') != 'USLACKBOT']
    return jsonify(sorted(user_list, key=lambda x: x.get('real_name', '').lower()))

# ============================================================
# Main
# ============================================================

def find_available_port(start_port=8080, max_attempts=20):
    """Find an available port starting from start_port."""
    import socket
    for port in range(start_port, start_port + max_attempts):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('127.0.0.1', port))
                return port
        except OSError:
            continue
    return None

def open_browser(port):
    """Open browser after a short delay."""
    import time
    time.sleep(1.5)
    webbrowser.open(f'http://127.0.0.1:{port}')

if __name__ == '__main__':
    print()
    print("  +-----------------------------------------+")
    print("  |       Slack Archive Viewer              |")
    print(f"  |       v{__version__:<33}|")
    print("  +-----------------------------------------+")
    print()
    print("  [*] Finding available port...")

    port = find_available_port()
    if port is None:
        print("  [!] Error: No available port found")
        sys.exit(1)

    print(f"  [*] Starting server...")
    print(f"  [>] URL: http://127.0.0.1:{port}")
    print()
    print("  Browser will open automatically.")
    print("  If not, please visit the URL above.")
    print("  Press Ctrl+C to stop the server.")
    print()
    
    # Open browser in background
    threading.Thread(target=open_browser, args=(port,), daemon=True).start()
    
    # Run server
    app.run(host='0.0.0.0', port=port, debug=False)
