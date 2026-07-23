/**
 * Pull a human-readable message out of a failed request.
 *
 * FastAPI puts the useful text in `response.data.detail`. Reaching for
 * `error.message` first never works with axios: it is always set to the
 * generic "Request failed with status code 422", so a `||` fallback after it
 * can never fire and the server's actual reason never reaches the user.
 *
 * `detail` is an array of objects for FastAPI validation errors, so those are
 * flattened rather than rendered as "[object Object]".
 */
export const getErrorMessage = (error: unknown, fallback: string): string => {
  const detail = (error as any)?.response?.data?.detail;

  if (typeof detail === "string" && detail.trim()) return detail;

  if (Array.isArray(detail)) {
    const messages = detail
      .map((d) => (typeof d === "string" ? d : d?.msg))
      .filter(Boolean);
    if (messages.length) return messages.join(". ");
  }

  return fallback;
};
