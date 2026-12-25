export function jsonPost(data) {
  return {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(data)
  };
}

async function readJson(response) {
  if (response.status === 204) return null;

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const detail = data?.detail;

    const message = Array.isArray(detail)
      ? detail.map(item => item.msg).join(", ")
      : typeof detail === "string"
        ? detail
        : `Request failed (${response.status})`;

    throw new Error(message);
  }

  return data;
}

export async function publicRequest(path, options = {}) {
  const response = await fetch(path, options);
  return readJson(response);
}

export function createApiClient(initialTokens, onExpired) {
  let tokens = initialTokens;
  let refreshing = null;

  async function refresh() {
    if (!tokens) {
      throw new Error("Please login again");
    }

    if (!refreshing) {
      refreshing = (async () => {
        try {
          tokens = await publicRequest(
            "/api/auth/refresh",
            jsonPost({
              refresh_token: tokens.refresh_token
            })
          );
        } catch (error) {
          tokens = null;
          onExpired();
          throw error;
        } finally {
          refreshing = null;
        }
      })();
    }

    await refreshing;
  }

  async function request(path, options = {}) {
    if (!tokens) {
      throw new Error("Please login again");
    }

    const previousToken = tokens.access_token;

    function send() {
      return fetch(path, {
        ...options,
        headers: {
          ...options.headers,
          Authorization: `Bearer ${tokens.access_token}`
        }
      });
    }

    let response = await send();

    if (response.status === 401) {
      if (tokens?.access_token === previousToken) {
        await refresh();
      }

      if (!tokens) {
        throw new Error("Session expired");
      }

      response = await send();

      if (response.status === 401) {
        tokens = null;
        onExpired();
      }
    }

    if (!response.ok) {
      await readJson(response);
    }

    return response;
  }

  return {
    request,

    async json(path, options = {}) {
      return readJson(await request(path, options));
    },

    async logout() {
      try {
        await request("/api/auth/logout", {
          method: "POST"
        });
      } finally {
        tokens = null;
      }
    }
  };
}

export async function streamChat(client, payload, onEvent) {
  const response = await client.request(
    "/api/chat/stream",
    {
      ...jsonPost(payload),
      headers: {
        "Content-Type": "application/json",
        Accept: "text/event-stream"
      }
    }
  );

  if (!response.body) {
    throw new Error("Streaming response unavailable");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  let buffer = "";
  let completed = false;

  try {
    while (true) {
      const { done, value } = await reader.read();

      buffer += done
        ? decoder.decode()
        : decoder.decode(value, { stream: true });

      const events = buffer.split(/\r?\n\r?\n/);

      buffer = events.pop();

      for (const block of events) {
        let event = "message";
        const lines = [];

        for (const line of block.split(/\r?\n/)) {
          if (line.startsWith("event:")) {
            event = line.slice(6).trim();
          }

          if (line.startsWith("data:")) {
            lines.push(
              line.slice(5).replace(/^ /, "")
            );
          }
        }

        if (!lines.length) continue;

        const data = JSON.parse(lines.join("\n"));

        if (event === "error") {
          throw new Error(
            data.message || "Response generation failed"
          );
        }

        if (event === "done") {
          completed = true;
        }

        onEvent(event, data);
      }

      if (done) break;
    }

    if (!completed) {
      throw new Error("The response stream ended unexpectedly");
    }
  } finally {
    if (!completed) {
      await reader.cancel().catch(() => {});
    }

    reader.releaseLock();
  }
}