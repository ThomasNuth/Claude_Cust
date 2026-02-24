# Slack Status Updater

A Slack app that lets you quickly update your status using slash commands, presets, and an interactive modal.

## Features

- **Slash commands**: `/status` to open picker, `/status meeting` for presets, `/status :emoji: text 30` for custom
- **Presets**: meeting, lunch, focus, brb, vacation, sick, remote, commuting
- **Interactive modal**: dropdown presets, custom emoji/text/duration
- **App Home tab**: see current status and one-click preset buttons
- **Auto-expiry**: statuses can auto-clear after a set duration

## Setup

### 1. Create a Slack App

1. Go to [api.slack.com/apps](https://api.slack.com/apps) and click **Create New App** > **From scratch**
2. Name it (e.g., "Status Updater") and select your workspace

### 2. Configure the App

**Enable Socket Mode:**
- Go to **Socket Mode** in the sidebar and toggle it on
- Generate an app-level token with `connections:write` scope (save this as `SLACK_APP_TOKEN`)

**Add Bot Scopes** (OAuth & Permissions > Scopes > Bot Token Scopes):
- `commands`
- `users.profile:read`
- `users.profile:write`
- `users:read`

**Create Slash Commands** (Slash Commands > Create New Command):
- `/status` - Set or manage your Slack status
- `/statushelp` - Show status command help

**Enable App Home** (App Home):
- Toggle on **Home Tab**

**Enable Events** (Event Subscriptions):
- Toggle on and subscribe to `app_home_opened` bot event

**Install to Workspace:**
- Go to **Install App** and install it
- Copy the **Bot User OAuth Token** (starts with `xoxb-`)

### 3. Run the App

```bash
# Install dependencies
npm install

# Copy the example env and fill in your tokens
cp .env.example .env
# Edit .env with your actual values

# Start the app
npm start

# Or for development with auto-reload (Node 18+)
npm run dev
```

### 4. Environment Variables

| Variable | Description |
|---|---|
| `SLACK_BOT_TOKEN` | Bot User OAuth Token (`xoxb-...`) |
| `SLACK_SIGNING_SECRET` | App Signing Secret (from Basic Information) |
| `SLACK_APP_TOKEN` | App-Level Token for Socket Mode (`xapp-...`) |
| `PORT` | Server port (default: 3000) |

## Usage

| Command | Description |
|---|---|
| `/status` | Open interactive status picker modal |
| `/status clear` | Clear your status |
| `/status current` | Show your current status |
| `/status meeting` | Set a preset (meeting, lunch, focus, etc.) |
| `/status :emoji: text 30` | Custom status with optional duration in minutes |
| `/statushelp` | Show all available commands and presets |

## Customizing Presets

Edit `src/presets.js` to add, remove, or modify status presets:

```js
module.exports = {
  mypreset: {
    status_text: "My custom status",
    status_emoji: ":star:",
    duration: 60,  // minutes, 0 = no auto-expiry
  },
};
```

## Project Structure

```
├── src/
│   ├── app.js        # Main Bolt app, commands, modals, home tab
│   ├── presets.js     # Status preset definitions
│   └── status.js      # Status get/set/clear logic
├── .env.example       # Environment variable template
├── .gitignore
├── package.json
└── README.md
```
