process.env.NEXT_PUBLIC_API_BASE_URL = "http://localhost/api/v1";

if (typeof EventSource === "undefined") {
  globalThis.EventSource = class EventSource {
    static readonly CONNECTING = 0;
    static readonly OPEN = 1;
    static readonly CLOSED = 2;
    readonly CONNECTING = 0;
    readonly OPEN = 1;
    readonly CLOSED = 2;
    readonly readyState = EventSource.CONNECTING;
    readonly url = "";
    readonly withCredentials = false;
    onopen: ((this: EventSource, ev: Event) => unknown) | null = null;
    onmessage: ((this: EventSource, ev: MessageEvent) => unknown) | null = null;
    onerror: ((this: EventSource, ev: Event) => unknown) | null = null;

    constructor(_url: string | URL, _init?: EventSourceInit) {}

    addEventListener() {}
    removeEventListener() {}
    dispatchEvent(): boolean {
      return false;
    }
    close() {}
  } as unknown as typeof EventSource;
}

