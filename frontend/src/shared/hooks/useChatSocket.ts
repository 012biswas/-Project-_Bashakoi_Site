import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";

import { client } from "@/api/client";
import { unwrap } from "@/api/unwrap";

const MAX_BACKOFF_MS = 30_000;

export function nextDelay(attempt: number): number {
  return Math.min(1000 * 2 ** attempt, MAX_BACKOFF_MS);
}

function socketUrl(ticket: string): string {
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}/api/v1/ws/chat?ticket=${encodeURIComponent(ticket)}`;
}

/**
 * Server-push channel for one conversation. Messages are still sent over REST; the socket only
 * tells us when to refetch. A 30-second single-use ticket is fetched before every (re)connect,
 * and reconnects back off exponentially.
 */
export function useChatSocket(conversationId: string | undefined) {
  const qc = useQueryClient();
  const [connected, setConnected] = useState(false);
  const attempt = useRef(0);

  useEffect(() => {
    if (!conversationId) return;
    let socket: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let stopped = false;

    async function connect() {
      try {
        const { ticket } = unwrap(
          await client.POST("/ws/ticket", { body: { conversation_id: conversationId! } }),
        );
        if (stopped) return;
        socket = new WebSocket(socketUrl(ticket));
        socket.onopen = () => {
          attempt.current = 0;
          setConnected(true);
        };
        socket.onmessage = () => {
          void qc.invalidateQueries({ queryKey: ["chat", "messages", conversationId] });
          void qc.invalidateQueries({ queryKey: ["chat", "conversations"] });
        };
        socket.onclose = () => {
          setConnected(false);
          if (!stopped) retry();
        };
      } catch {
        if (!stopped) retry();
      }
    }

    function retry() {
      timer = setTimeout(() => void connect(), nextDelay(attempt.current++));
    }

    void connect();
    return () => {
      stopped = true;
      clearTimeout(timer);
      socket?.close();
      setConnected(false);
    };
  }, [conversationId, qc]);

  return { connected };
}
