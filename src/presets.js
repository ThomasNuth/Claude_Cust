// Status presets - add or modify these to customize your quick-set statuses
const presets = {
  meeting: {
    status_text: "In a meeting",
    status_emoji: ":calendar:",
    duration: 60, // minutes
  },
  lunch: {
    status_text: "Out for lunch",
    status_emoji: ":knife_fork_plate:",
    duration: 60,
  },
  focus: {
    status_text: "Focus time - do not disturb",
    status_emoji: ":headphones:",
    duration: 120,
  },
  brb: {
    status_text: "Be right back",
    status_emoji: ":brb:",
    duration: 15,
  },
  vacation: {
    status_text: "On vacation",
    status_emoji: ":palm_tree:",
    duration: 0, // no auto-expiry
  },
  sick: {
    status_text: "Out sick",
    status_emoji: ":face_with_thermometer:",
    duration: 0,
  },
  remote: {
    status_text: "Working remotely",
    status_emoji: ":house_with_garden:",
    duration: 0,
  },
  commuting: {
    status_text: "Commuting",
    status_emoji: ":bus:",
    duration: 45,
  },
};

module.exports = presets;
