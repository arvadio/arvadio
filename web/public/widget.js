/** Same-origin embeds use the host's existing login session. */
if (!customElements.get("arvadio-chat"))
  customElements.define(
    "arvadio-chat",
    class extends HTMLElement {
      connectedCallback() {
        if (this.shadowRoot) return;
        const url = new URL(
          this.getAttribute("endpoint") || "/assistant/",
          location.href,
        );
        if (
          url.origin !== location.origin ||
          url.search ||
          url.hash ||
          url.username ||
          url.password
        )
          throw new Error("Use a same-origin Arvadio mount path.");
        if (!url.pathname.endsWith("/")) url.pathname += "/";
        const root = this.attachShadow({ mode: "open" });
        const frame = document.createElement("iframe"),
          toggle = document.createElement("button");
        frame.title = this.getAttribute("title") || "Chat";
        frame.src = url.href;
        frame.loading = "lazy";
        const mode = this.getAttribute("layout") || "inline";
        const style = document.createElement("style");
        style.textContent = `:host{display:block}iframe{border:0;width:100%;height:var(--arvadio-height, min(75dvh,720px));border-radius:16px}button{border:0;font:600 15px system-ui;background:var(--arvadio-color,#633edd);color:white;padding:13px 20px;border-radius:30px;cursor:pointer}:host([layout="sidebar"]) iframe,:host([layout="floating"]) iframe{position:fixed;right:12px;bottom:76px;width:min(420px,calc(100vw - 24px));max-height:calc(100dvh - 92px);box-shadow:0 8px 45px #0003;z-index:1000}:host([layout="sidebar"]) iframe{top:0;right:0;height:100dvh;max-height:100dvh;border-radius:0}:host([layout="floating"]) button{position:fixed;bottom:16px;right:16px;z-index:1001}`;
        root.append(style, frame);
        if (mode === "floating") {
          frame.hidden = true;
          toggle.type = "button";
          toggle.textContent = frame.title;
          toggle.setAttribute("aria-expanded", "false");
          toggle.onclick = () => {
            frame.hidden = !frame.hidden;
            toggle.setAttribute("aria-expanded", String(!frame.hidden));
            toggle.textContent = frame.hidden ? frame.title : "Close";
          };
          root.append(toggle);
        }
      }
    },
  );
