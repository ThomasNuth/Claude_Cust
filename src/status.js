const presets = require("./presets");

/**
 * Calculate the Unix timestamp for status expiration.
 * Returns 0 for no expiration.
 */
function getExpiration(minutes) {
  if (!minutes || minutes <= 0) return 0;
  return Math.floor(Date.now() / 1000) + minutes * 60;
}

/**
 * Set a user's Slack status using a preset name.
 */
async function setPresetStatus(client, userId, presetName) {
  const preset = presets[presetName];
  if (!preset) {
    return {
      ok: false,
      error: `Unknown preset "${presetName}". Available: ${Object.keys(presets).join(", ")}`,
    };
  }

  return setCustomStatus(
    client,
    userId,
    preset.status_text,
    preset.status_emoji,
    preset.duration
  );
}

/**
 * Set a custom status with arbitrary text, emoji, and duration.
 */
async function setCustomStatus(client, userId, text, emoji, durationMinutes) {
  const expiration = getExpiration(durationMinutes);
  const statusEmoji = emoji || "";
  const statusText = text || "";

  const result = await client.users.profile.set({
    user: userId,
    profile: JSON.stringify({
      status_text: statusText,
      status_emoji: statusEmoji,
      status_expiration: expiration,
    }),
  });

  return result;
}

/**
 * Clear a user's Slack status.
 */
async function clearStatus(client, userId) {
  const result = await client.users.profile.set({
    user: userId,
    profile: JSON.stringify({
      status_text: "",
      status_emoji: "",
      status_expiration: 0,
    }),
  });

  return result;
}

/**
 * Get a user's current status.
 */
async function getStatus(client, userId) {
  const result = await client.users.profile.get({ user: userId });
  const profile = result.profile;

  return {
    text: profile.status_text || "",
    emoji: profile.status_emoji || "",
    expiration: profile.status_expiration || 0,
  };
}

module.exports = {
  setPresetStatus,
  setCustomStatus,
  clearStatus,
  getStatus,
  getExpiration,
};
