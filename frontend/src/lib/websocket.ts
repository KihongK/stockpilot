import { WS_URL } from '@/lib/constants';
import type { RealtimePriceUpdate } from '@/types/api';

type MessageCallback = (update: RealtimePriceUpdate) => void;

export class WebSocketManager {
  private ws: WebSocket | null = null;
  private subscriptions: Set<string> = new Set();
  private callbacks: Set<MessageCallback> = new Set();
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private reconnectDelay = 1000;
  private maxReconnectDelay = 30000;
  private isConnecting = false;
  private shouldConnect = false;

  connect(): void {
    if (this.isConnecting || this.ws?.readyState === WebSocket.OPEN) return;
    this.shouldConnect = true;
    this.isConnecting = true;

    try {
      this.ws = new WebSocket(WS_URL);

      this.ws.onopen = () => {
        this.isConnecting = false;
        this.reconnectDelay = 1000;
        // Re-subscribe all symbols after reconnect
        if (this.subscriptions.size > 0) {
          this.sendSubscription([...this.subscriptions]);
        }
      };

      this.ws.onmessage = (event: MessageEvent) => {
        try {
          const data: RealtimePriceUpdate = JSON.parse(event.data as string);
          this.callbacks.forEach((cb) => cb(data));
        } catch {
          // ignore malformed messages
        }
      };

      this.ws.onerror = () => {
        this.isConnecting = false;
      };

      this.ws.onclose = () => {
        this.isConnecting = false;
        this.ws = null;
        if (this.shouldConnect) {
          this.scheduleReconnect();
        }
      };
    } catch {
      this.isConnecting = false;
      this.scheduleReconnect();
    }
  }

  disconnect(): void {
    this.shouldConnect = false;
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    this.ws?.close();
    this.ws = null;
  }

  subscribe(symbols: string[]): void {
    symbols.forEach((s) => this.subscriptions.add(s));
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.sendSubscription(symbols);
    } else {
      this.connect();
    }
  }

  unsubscribe(symbols: string[]): void {
    symbols.forEach((s) => this.subscriptions.delete(s));
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ action: 'unsubscribe', symbols }));
    }
    if (this.subscriptions.size === 0) {
      this.disconnect();
    }
  }

  onMessage(callback: MessageCallback): () => void {
    this.callbacks.add(callback);
    return () => this.callbacks.delete(callback);
  }

  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }

  private sendSubscription(symbols: string[]): void {
    this.ws?.send(JSON.stringify({ action: 'subscribe', symbols }));
  }

  private scheduleReconnect(): void {
    this.reconnectTimer = setTimeout(() => {
      this.reconnectDelay = Math.min(
        this.reconnectDelay * 2,
        this.maxReconnectDelay,
      );
      this.connect();
    }, this.reconnectDelay);
  }
}

// Singleton instance
export const wsManager = new WebSocketManager();
