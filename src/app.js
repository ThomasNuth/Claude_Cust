require("dotenv").config();
const { App } = require("@slack/bolt");
const presets = require("./presets");
const {
  setPresetStatus,
  setCustomStatus,
  clearStatus,
  getStatus,
} = require("./status");

const app = new App({
  token: process.env.SLACK_BOT_TOKEN,
  signingSecret: process.env.SLACK_SIGNING_SECRET,
  appToken: process.env.SLACK_APP_TOKEN,
  socketMode: true,
});

// --- /status slash command ---
// Usage:
//   /status                  -> opens interactive modal
//   /status clear            -> clears your status
//   /status meeting          -> sets a preset status
//   /status :emoji: text 30  -> custom status with optional duration in minutes
app.command("/status", async ({ command, ack, client, respond }) => {
  await ack();

  const args = command.text.trim();

  // No arguments -> open the interactive modal
  if (!args) {
    await openStatusModal(client, command.trigger_id, command.user_id);
    return;
  }

  // "clear" -> clear status
  if (args === "clear") {
    try {
      await clearStatus(client, command.user_id);
      await respond({ text: "Status cleared.", response_type: "ephemeral" });
    } catch (err) {
      await respond({
        text: `Failed to clear status: ${err.message}`,
        response_type: "ephemeral",
      });
    }
    return;
  }

  // "current" -> show current status
  if (args === "current") {
    try {
      const current = await getStatus(client, command.user_id);
      const expStr = current.expiration
        ? `Expires: <!date^${current.expiration}^{date_short_pretty} at {time}|${new Date(current.expiration * 1000).toISOString()}>`
        : "No expiration";
      const statusStr = current.text
        ? `${current.emoji} ${current.text} (${expStr})`
        : "No status set.";
      await respond({ text: statusStr, response_type: "ephemeral" });
    } catch (err) {
      await respond({
        text: `Failed to get status: ${err.message}`,
        response_type: "ephemeral",
      });
    }
    return;
  }

  // Check if it's a preset name
  if (presets[args]) {
    try {
      await setPresetStatus(client, command.user_id, args);
      const p = presets[args];
      const durStr = p.duration ? ` (expires in ${p.duration} min)` : "";
      await respond({
        text: `Status set: ${p.status_emoji} ${p.status_text}${durStr}`,
        response_type: "ephemeral",
      });
    } catch (err) {
      await respond({
        text: `Failed to set status: ${err.message}`,
        response_type: "ephemeral",
      });
    }
    return;
  }

  // Parse custom status: :emoji: text [duration_minutes]
  const customMatch = args.match(/^(:[^:]+:)?\s*(.+?)(?:\s+(\d+))?$/);
  if (customMatch) {
    const emoji = customMatch[1] || "";
    const text = customMatch[2] || "";
    const duration = customMatch[3] ? parseInt(customMatch[3], 10) : 0;

    try {
      await setCustomStatus(client, command.user_id, text, emoji, duration);
      const durStr = duration ? ` (expires in ${duration} min)` : "";
      await respond({
        text: `Status set: ${emoji} ${text}${durStr}`,
        response_type: "ephemeral",
      });
    } catch (err) {
      await respond({
        text: `Failed to set status: ${err.message}`,
        response_type: "ephemeral",
      });
    }
    return;
  }

  await respond({
    text: 'Could not parse your status. Try `/status` for the interactive picker, or `/status help` for usage.',
    response_type: "ephemeral",
  });
});

// --- /status help ---
app.command("/statushelp", async ({ ack, respond }) => {
  await ack();

  const presetList = Object.entries(presets)
    .map(([name, p]) => `  *${name}*: ${p.status_emoji} ${p.status_text} (${p.duration ? p.duration + " min" : "no expiry"})`)
    .join("\n");

  const helpText = `*Slack Status Updater*

*Usage:*
  \`/status\` - Open interactive status picker
  \`/status clear\` - Clear your status
  \`/status current\` - Show your current status
  \`/status <preset>\` - Set a preset status
  \`/status :emoji: Your text 30\` - Custom status (30 = minutes)

*Available Presets:*
${presetList}`;

  await respond({ text: helpText, response_type: "ephemeral" });
});

// --- Interactive modal for setting status ---
async function openStatusModal(client, triggerId, userId) {
  const presetOptions = Object.entries(presets).map(([name, p]) => ({
    text: {
      type: "plain_text",
      text: `${p.status_emoji} ${name} - ${p.status_text}`,
    },
    value: name,
  }));

  await client.views.open({
    trigger_id: triggerId,
    view: {
      type: "modal",
      callback_id: "status_modal",
      private_metadata: userId,
      title: { type: "plain_text", text: "Set Your Status" },
      submit: { type: "plain_text", text: "Set Status" },
      close: { type: "plain_text", text: "Cancel" },
      blocks: [
        {
          type: "section",
          text: {
            type: "mrkdwn",
            text: "*Quick presets:*",
          },
        },
        {
          type: "actions",
          block_id: "preset_actions",
          elements: [
            {
              type: "static_select",
              action_id: "preset_select",
              placeholder: {
                type: "plain_text",
                text: "Choose a preset...",
              },
              options: presetOptions,
            },
            {
              type: "button",
              action_id: "clear_status_btn",
              text: { type: "plain_text", text: "Clear Status" },
              style: "danger",
            },
          ],
        },
        { type: "divider" },
        {
          type: "section",
          text: { type: "mrkdwn", text: "*Or set a custom status:*" },
        },
        {
          type: "input",
          block_id: "custom_emoji",
          optional: true,
          element: {
            type: "plain_text_input",
            action_id: "emoji_input",
            placeholder: {
              type: "plain_text",
              text: ":speech_balloon:",
            },
          },
          label: { type: "plain_text", text: "Emoji" },
        },
        {
          type: "input",
          block_id: "custom_text",
          optional: true,
          element: {
            type: "plain_text_input",
            action_id: "text_input",
            placeholder: {
              type: "plain_text",
              text: "What's your status?",
            },
          },
          label: { type: "plain_text", text: "Status Text" },
        },
        {
          type: "input",
          block_id: "custom_duration",
          optional: true,
          element: {
            type: "static_select",
            action_id: "duration_select",
            placeholder: {
              type: "plain_text",
              text: "Don't clear",
            },
            options: [
              {
                text: { type: "plain_text", text: "Don't clear" },
                value: "0",
              },
              {
                text: { type: "plain_text", text: "15 minutes" },
                value: "15",
              },
              {
                text: { type: "plain_text", text: "30 minutes" },
                value: "30",
              },
              {
                text: { type: "plain_text", text: "1 hour" },
                value: "60",
              },
              {
                text: { type: "plain_text", text: "2 hours" },
                value: "120",
              },
              {
                text: { type: "plain_text", text: "4 hours" },
                value: "240",
              },
              {
                text: { type: "plain_text", text: "Today" },
                value: "480",
              },
            ],
          },
          label: { type: "plain_text", text: "Clear after" },
        },
      ],
    },
  });
}

// Handle preset selection from modal
app.action("preset_select", async ({ ack, action, body, client }) => {
  await ack();
  const presetName = action.selected_option.value;
  const userId = body.user.id;

  try {
    await setPresetStatus(client, userId, presetName);
    // Update the modal to confirm
    await client.views.update({
      view_id: body.view.id,
      view: {
        type: "modal",
        title: { type: "plain_text", text: "Status Updated" },
        close: { type: "plain_text", text: "Done" },
        blocks: [
          {
            type: "section",
            text: {
              type: "mrkdwn",
              text: `Status set to *${presetName}*: ${presets[presetName].status_emoji} ${presets[presetName].status_text}`,
            },
          },
        ],
      },
    });
  } catch (err) {
    console.error("Failed to set preset status:", err);
  }
});

// Handle clear status button from modal
app.action("clear_status_btn", async ({ ack, body, client }) => {
  await ack();
  const userId = body.user.id;

  try {
    await clearStatus(client, userId);
    await client.views.update({
      view_id: body.view.id,
      view: {
        type: "modal",
        title: { type: "plain_text", text: "Status Cleared" },
        close: { type: "plain_text", text: "Done" },
        blocks: [
          {
            type: "section",
            text: {
              type: "mrkdwn",
              text: "Your status has been cleared.",
            },
          },
        ],
      },
    });
  } catch (err) {
    console.error("Failed to clear status:", err);
  }
});

// Handle modal submission (custom status)
app.view("status_modal", async ({ ack, view, client }) => {
  const userId = view.private_metadata;
  const values = view.state.values;

  const emoji = values.custom_emoji?.emoji_input?.value || "";
  const text = values.custom_text?.text_input?.value || "";
  const duration = parseInt(
    values.custom_duration?.duration_select?.selected_option?.value || "0",
    10
  );

  if (!emoji && !text) {
    await ack({
      response_action: "errors",
      errors: {
        custom_text: "Please provide status text or choose a preset above.",
      },
    });
    return;
  }

  try {
    await setCustomStatus(client, userId, text, emoji, duration);
    await ack();
  } catch (err) {
    console.error("Failed to set custom status:", err);
    await ack({
      response_action: "errors",
      errors: {
        custom_text: `Error: ${err.message}`,
      },
    });
  }
});

// --- App Home tab ---
app.event("app_home_opened", async ({ event, client }) => {
  const userId = event.user;

  try {
    const current = await getStatus(client, userId);
    const statusDisplay = current.text
      ? `${current.emoji} ${current.text}`
      : "_No status set_";

    const presetBlocks = Object.entries(presets).map(([name, p]) => ({
      type: "section",
      text: {
        type: "mrkdwn",
        text: `*${name}*: ${p.status_emoji} ${p.status_text} (${p.duration ? p.duration + " min" : "no expiry"})`,
      },
      accessory: {
        type: "button",
        text: { type: "plain_text", text: "Set" },
        action_id: `home_preset_${name}`,
        value: name,
      },
    }));

    await client.views.publish({
      user_id: userId,
      view: {
        type: "home",
        blocks: [
          {
            type: "header",
            text: {
              type: "plain_text",
              text: "Slack Status Updater",
            },
          },
          {
            type: "section",
            text: {
              type: "mrkdwn",
              text: `*Current status:* ${statusDisplay}`,
            },
            accessory: {
              type: "button",
              text: { type: "plain_text", text: "Clear Status" },
              action_id: "home_clear_status",
              style: "danger",
            },
          },
          { type: "divider" },
          {
            type: "header",
            text: { type: "plain_text", text: "Quick Presets" },
          },
          ...presetBlocks,
          { type: "divider" },
          {
            type: "section",
            text: {
              type: "mrkdwn",
              text: "Use `/status` for the full interactive picker, or `/statushelp` for all commands.",
            },
          },
        ],
      },
    });
  } catch (err) {
    console.error("Failed to publish app home:", err);
  }
});

// Handle preset buttons on the Home tab
for (const name of Object.keys(presets)) {
  app.action(`home_preset_${name}`, async ({ ack, body, client }) => {
    await ack();
    const userId = body.user.id;
    try {
      await setPresetStatus(client, userId, name);
      // Re-publish home tab to reflect the change
      await refreshHome(client, userId);
    } catch (err) {
      console.error(`Failed to set preset ${name} from home:`, err);
    }
  });
}

// Handle clear status from Home tab
app.action("home_clear_status", async ({ ack, body, client }) => {
  await ack();
  const userId = body.user.id;
  try {
    await clearStatus(client, userId);
    await refreshHome(client, userId);
  } catch (err) {
    console.error("Failed to clear status from home:", err);
  }
});

async function refreshHome(client, userId) {
  // Trigger a re-render by simulating the home opened event handler logic
  const current = await getStatus(client, userId);
  const statusDisplay = current.text
    ? `${current.emoji} ${current.text}`
    : "_No status set_";

  const presetBlocks = Object.entries(presets).map(([name, p]) => ({
    type: "section",
    text: {
      type: "mrkdwn",
      text: `*${name}*: ${p.status_emoji} ${p.status_text} (${p.duration ? p.duration + " min" : "no expiry"})`,
    },
    accessory: {
      type: "button",
      text: { type: "plain_text", text: "Set" },
      action_id: `home_preset_${name}`,
      value: name,
    },
  }));

  await client.views.publish({
    user_id: userId,
    view: {
      type: "home",
      blocks: [
        {
          type: "header",
          text: { type: "plain_text", text: "Slack Status Updater" },
        },
        {
          type: "section",
          text: {
            type: "mrkdwn",
            text: `*Current status:* ${statusDisplay}`,
          },
          accessory: {
            type: "button",
            text: { type: "plain_text", text: "Clear Status" },
            action_id: "home_clear_status",
            style: "danger",
          },
        },
        { type: "divider" },
        {
          type: "header",
          text: { type: "plain_text", text: "Quick Presets" },
        },
        ...presetBlocks,
        { type: "divider" },
        {
          type: "section",
          text: {
            type: "mrkdwn",
            text: "Use `/status` for the full interactive picker, or `/statushelp` for all commands.",
          },
        },
      ],
    },
  });
}

// --- Start the app ---
(async () => {
  const port = process.env.PORT || 3000;
  await app.start(port);
  console.log(`Slack Status App is running on port ${port}`);
})();
