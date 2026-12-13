// X (Twitter) home timeline ad filter for Surge.
// Converted from iZikaLi's Stash override (response-jq) to a Surge
// http-response script; the filtering logic is identical:
// drop timeline entries whose entryId starts with "promoted" or that
// carry content.itemContent.promotedMetadata. Anything unexpected
// returns the original body untouched.
//
// Original: https://raw.githubusercontent.com/iZikaLi/-Stash-config/refs/heads/main/Stash/去广告/X-No-Ads-Zika-2026.stoverride
// Author: zika

let body = $response.body;

try {
  const obj = JSON.parse(body);
  const instructions =
    obj && obj.data && obj.data.home &&
    obj.data.home.home_timeline_urt &&
    obj.data.home.home_timeline_urt.instructions;

  if (Array.isArray(instructions)) {
    for (const instruction of instructions) {
      if (instruction && Array.isArray(instruction.entries)) {
        instruction.entries = instruction.entries.filter((entry) => {
          if (!entry) return true;
          const promotedId =
            typeof entry.entryId === "string" &&
            entry.entryId.startsWith("promoted");
          const promotedMeta =
            entry.content &&
            entry.content.itemContent &&
            entry.content.itemContent.promotedMetadata != null;
          return !promotedId && !promotedMeta;
        });
      }
    }
    body = JSON.stringify(obj);
  }
} catch (e) {
  // Not JSON or unexpected shape: pass the original body through.
}

$done({ body });
