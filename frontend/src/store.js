// One subscription for all panels and cards of a page.
const PRESETS = "/light_studio_static/presets.json?v=0.3.1";
let gallery;
let current;

export const loadGallery = () => {
  gallery ??= fetch(PRESETS)
    .then((r) => {
      if (!r.ok) throw new Error(`presets.json: ${r.status}`);
      return r.json();
    })
    .then((raw) => ({ ...raw, byId: Object.fromEntries(raw.presets.map((p) => [p.id, p])) }))
    .catch((err) => {
      gallery = undefined;
      throw err;
    });
  return gallery;
};

export const subscribe = (connection, listener) => {
  if (current?.connection !== connection) current = { connection, listeners: new Set() };
  const store = current;
  store.listeners.add(listener);
  if (store.view) listener(store.view);

  const connect = async () => {
    store.pending = true;
    try {
      const stop = await connection.subscribeMessage(
        (view) => {
          store.view = view;
          store.listeners.forEach((f) => f(view));
        },
        { type: "light_studio/subscribe" }
      );
      if (store.listeners.size) store.stop = stop;
      else stop();
    } catch (err) {
      store.listeners.forEach((f) => f(undefined, err));
      // The integration is not loaded yet or was reloaded.
      if (store.listeners.size) store.retry = setTimeout(connect, 5000);
    }
    store.pending = false;
  };
  if (!store.stop && !store.pending && !store.retry) connect();

  return () => {
    store.listeners.delete(listener);
    if (store.listeners.size) return;
    clearTimeout(store.retry);
    store.stop?.();
    if (current === store) current = undefined;
  };
};
