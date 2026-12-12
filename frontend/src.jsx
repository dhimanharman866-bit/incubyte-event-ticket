import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Ticket,
  LogOut,
  MapPin,
  SlidersHorizontal,
  Search,
  Plus,
  X,
  CalendarDays,
  ArrowUpRight,
  Check,
} from "lucide-react";
import "./style.css";

const money = (n) =>
  Number(n).toLocaleString("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 0,
  });
const when = (e) =>
  new Date(e.starts_at).toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
const started = (e) => Date.parse(e.starts_at) <= Date.now();
const localDate = (s) => {
  const d = new Date(s);
  return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
};
const logo = (
  <strong className="flex items-center gap-2 text-2xl tracking-tight">
    <Ticket className="rotate-[-18deg]" color="#e64924" size={32} /> encore
  </strong>
);
function Poster({ event: e }) {
  const i = [
    "concert",
    "theatre",
    "conference",
    "sports",
    "comedy",
    "workshop",
  ].indexOf(e.category.toLowerCase());
  const [bg, ink, accent] = [
    ["#ff6948", "#321b4e", "#ffdb85"],
    ["#bbb2fc", "#362466", "#ff6849"],
    ["#c5e8fd", "#174da4", "#ffffff"],
    ["#d4ef63", "#194538", "#f9ffe0"],
    ["#ffc15a", "#ad3026", "#ffdca6"],
    ["#82ddc5", "#00483c", "#ecfd97"],
  ][i < 0 ? e.id % 6 : i];
  return (
    <div className="poster" style={{ background: bg, color: ink }}>
      <svg
        viewBox="0 0 360 154"
        preserveAspectRatio="xMidYMid slice"
        aria-hidden="true"
      >
        <circle cx="272" cy="75" r="68" fill={accent} />
        {Array.from({ length: 20 }, (_, n) =>
          i === 1 || i === 4 ? (
            <ellipse
              key={n}
              cx="248"
              cy="79"
              rx="100"
              ry="27"
              transform={"rotate(" + n * 9 + " 248 79)"}
              stroke={ink}
              fill="none"
              strokeWidth="3"
            />
          ) : i === 2 || i === 5 ? (
            <rect
              key={n}
              x={145 + n * 6}
              y={-42 + n * 6}
              width="128"
              height="128"
              transform="rotate(25 260 70)"
              stroke={ink}
              fill="none"
              strokeWidth="3"
            />
          ) : (
            <path
              key={n}
              d={
                "M-10 " +
                (100 + n * 6) +
                " Q110 " +
                (245 - n * 4) +
                " 192 " +
                (60 + n * 6) +
                " T390 " +
                (50 + n * 6)
              }
              stroke={ink}
              fill="none"
              strokeWidth="3.6"
            />
          ),
        )}
      </svg>
      <span>{e.category}</span>
    </div>
  );
}
async function api(path, method = "GET", body) {
  const token = JSON.parse(
    sessionStorage.getItem("session") || "null",
  )?.access_token;
  const res = await fetch("/api/" + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: "Bearer " + token } : {}),
    },
    body: body && JSON.stringify(body),
  });
  if (res.status === 204) return;
  const data = await res.json();
  if (!res.ok)
    throw Error(
      Array.isArray(data.detail)
        ? data.detail.map((d) => d.loc.at(-1) + " · " + d.msg).join(", ")
        : data.detail || "Request failed",
    );
  return data;
}
function Field({ label, name, type = "text", value, ...props }) {
  return (
    <label>
      {label}
      <input name={name} type={type} defaultValue={value} required {...props} />
    </label>
  );
}
function App() {
  const [session, setSession] = useState(() =>
    JSON.parse(sessionStorage.getItem("session") || "null"),
  );
  const [register, setRegister] = useState(false),
    [mine, setMine] = useState(false),
    [items, setItems] = useState(null);
  const [query, setQuery] = useState(""),
    [filters, setFilters] = useState(false),
    [modal, setModal] = useState(null);
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [notice, setNotice] = useState(""),
    [revision, reload] = useState(0);
  const [, tick] = useState(0);
  useEffect(() => {
    const id = setInterval(() => tick((n) => n + 1), 1000);
    return () => clearInterval(id);
  }, []);
  useEffect(() => {
    if (!session) return;
    let active = true;
    setItems(null);
    api(mine ? "bookings/me" : "events/search?" + query)
      .then((data) => {
        if (active) setItems(data);
      })
      .catch((e) => {
        if (active) {
          setError(e.message);
          setItems([]);
        }
      });
    return () => {
      active = false;
    };
  }, [session, mine, query, revision]);
  function open(action, event = {}) {
    setModal(action ? { action, event } : null);
    setError("");
    setNotice("");
  }
  async function run(fn) {
    setBusy(true);
    setError("");
    try {
      await fn();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  function auth(ev) {
    ev.preventDefault();
    const body = Object.fromEntries(new FormData(ev.currentTarget));
    run(async () => {
      if (register) await api("auth/register", "POST", body);
      const data = await api("auth/login", "POST", body);
      sessionStorage.setItem("session", JSON.stringify(data));
      setSession(data);
    });
  }
  const warning = error && (
    <p role="alert" className="text-red-700 my-3">
      {error}
    </p>
  );
  if (!session)
    return (
      <main className="auth">
        <section>
          {logo}
          <h1>{register ? "Join Encore" : "Welcome back"}</h1>
          <p>
            {register
              ? "Create an account to book your first show."
              : "Sign in to discover events and manage tickets."}
          </p>
          <form onSubmit={auth} className="grid gap-5 mt-7">
            <Field label="Email" name="email" type="email" />
            <Field
              label="Password"
              name="password"
              type="password"
              minLength={8}
              placeholder="At least 8 characters"
            />
            {warning}
            <button disabled={busy}>
              {register ? "Create account" : "Sign in"}{" "}
              <ArrowUpRight size={18} />
            </button>
          </form>
          <button
            className="link w-full mt-3"
            onClick={() => {
              setRegister(!register);
              setError("");
            }}
          >
            {register ? "Back to sign in" : "Create an account"}
          </button>
        </section>
      </main>
    );
  const { action, event: e } = modal || {};
  function submit(ev) {
    ev.preventDefault();
    const body = Object.fromEntries(new FormData(ev.currentTarget));
    run(async () => {
      const path = "events/" + e.id;
      if (action === "Book tickets")
        await api(path + "/book", "POST", { tickets: +body.tickets });
      if (action === "Cancel booking")
        await api("bookings/" + e.id + "/cancel", "POST");
      if (action === "Add seats")
        await api(path + "/add-seats", "POST", { seats: +body.seats });
      if (action === "Delete event") await api(path, "DELETE");
      if (action === "New event" || action === "Edit event") {
        body.starts_at = new Date(body.starts_at).toISOString();
        if (!e.id) body.seats = +body.seats;
        await api(e.id ? path : "events", e.id ? "PUT" : "POST", body);
      }
      open(null);
      setNotice(
        {
          "Book tickets": "Booking confirmed",
          "Cancel booking": "Booking cancelled",
          "Add seats": "Seats added",
          "Delete event": "Event deleted",
          "New event": "Event created",
          "Edit event": "Event updated",
        }[action],
      );
      reload((n) => n + 1);
    });
  }
  return (
    <>
      <header>
        <div className="wrap flex items-center justify-between flex-wrap gap-3">
          {logo}
          <nav>
            {["Discover", "My Bookings"].map((s, i) => (
              <button
                key={s}
                className={mine === !!i ? "active" : ""}
                onClick={() => {
                  open(null);
                  setMine(!!i);
                  setQuery("");
                }}
              >
                {s}
              </button>
            ))}
          </nav>
          <div className="flex items-center gap-3">
            {session.is_admin && <small>ADMIN</small>}
            <button
              className="link"
              aria-label="Sign out"
              onClick={() => {
                sessionStorage.clear();
                location.reload();
              }}
            >
              <LogOut size={20} />
            </button>
          </div>
        </div>
      </header>
      <main className="wrap pb-16">
        <div className="flex flex-wrap items-center justify-between gap-4 mt-10 mb-7">
          <div>
            <small>{mine ? "YOUR TICKETS" : "EVENT CALENDAR"}</small>
            <h1>
              {mine ? "My Bookings" : "Discover events"}
              <b>.</b>
            </h1>
          </div>
          {!mine && session.is_admin && (
            <button onClick={() => open("New event")}>
              <Plus size={18} /> New event
            </button>
          )}
        </div>
        {!mine && (
          <form
            className="filters"
            onSubmit={(ev) => {
              ev.preventDefault();
              setNotice("");
              setQuery(
                new URLSearchParams(
                  [...new FormData(ev.currentTarget)].filter(([, v]) => v),
                ).toString(),
              );
              reload((n) => n + 1);
            }}
          >
            <div className="flex flex-wrap gap-2">
              <input
                className="flex-1 min-w-40"
                aria-label="Event name"
                placeholder="Search by event name"
                name="name"
              />
              <button
                type="button"
                className="light"
                onClick={() => setFilters(!filters)}
              >
                <SlidersHorizontal size={17} />
                Filters
              </button>
              <button>
                <Search size={17} />
                Search
              </button>
            </div>
            <div
              className={
                filters
                  ? "grid sm:grid-cols-3 lg:grid-cols-6 gap-3 mt-4"
                  : "hidden"
              }
            >
              {[
                ["Venue", "venue"],
                ["Category", "category"],
                ["From", "date_from", "date"],
                ["Through", "date_to", "date"],
                ["Min price", "min_price", "number"],
                ["Max price", "max_price", "number"],
              ].map(([label, key, type]) => (
                <Field
                  key={key}
                  label={label}
                  name={key}
                  type={type}
                  required={false}
                  step={type === "number" ? ".01" : undefined}
                />
              ))}
            </div>
            {query && (
              <button
                className="link"
                type="reset"
                onClick={() => setQuery("")}
              >
                Clear search ×
              </button>
            )}
          </form>
        )}
        {!modal && warning}
        {notice && (
          <p
            role="status"
            className="flex items-center gap-2 text-emerald-800 my-4"
          >
            <Check size={18} />
            {notice}
          </p>
        )}
        <h2 className="my-6">
          {mine ? "Booking history" : "Upcoming events"}{" "}
          {items && <span className="count">{items.length}</span>}
        </h2>
        {items === null ? (
          "Loading…"
        ) : !items.length ? (
          <p>
            {mine
              ? "No bookings yet. Find an event in Discover."
              : "No events found. Try a different search."}
          </p>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {items.map((item) => {
              const unavailable = started(item) || item.seats === 0;
              return (
                <article key={item.id}>
                  <Poster event={item} />
                  <section>
                    <h3>{item.name}</h3>
                    <p>
                      <CalendarDays />
                      {when(item)}
                    </p>
                    <p>
                      <MapPin />
                      {item.venue}
                    </p>
                    <div className="row">
                      <div>
                        <strong>
                          {money(mine ? item.total_price : item.price)}
                        </strong>
                        <p>
                          {mine
                            ? item.tickets + " tickets · " + item.status
                            : item.seats + " seats left"}
                        </p>
                      </div>
                      {mine ? (
                        item.status === "confirmed" &&
                        !started(item) && (
                          <button
                            className="light"
                            onClick={() => open("Cancel booking", item)}
                          >
                            Cancel
                          </button>
                        )
                      ) : (
                        <button
                          disabled={unavailable}
                          onClick={() => open("Book tickets", item)}
                        >
                          {started(item)
                            ? "Started"
                            : unavailable
                              ? "Sold out"
                              : "Book"}{" "}
                          <ArrowUpRight size={16} />
                        </button>
                      )}
                    </div>
                    {!mine && session.is_admin && (
                      <div className="row admin">
                        {["Edit event", "Add seats", "Delete event"].map(
                          (a) => (
                            <button
                              className="link"
                              key={a}
                              onClick={() => open(a, item)}
                            >
                              {a}
                            </button>
                          ),
                        )}
                      </div>
                    )}
                  </section>
                </article>
              );
            })}
          </div>
        )}
      </main>
      {modal && (
        <dialog
          ref={(node) => {
            if (node && !node.open) node.showModal();
          }}
          onCancel={() => open(null)}
        >
          <div className="flex items-center justify-between">
            <h2>{action}</h2>
            <button
              aria-label="Close"
              className="link"
              onClick={() => open(null)}
            >
              <X />
            </button>
          </div>
          <form className="grid gap-4 mt-4" onSubmit={submit}>
            {["New event", "Edit event"].includes(action) ? (
              <>
                {["name", "code", "venue", "category"].map((k) => (
                  <Field
                    key={k}
                    label={k[0].toUpperCase() + k.slice(1)}
                    name={k}
                    value={e[k]}
                  />
                ))}
                <Field
                  label="Starts at"
                  type="datetime-local"
                  name="starts_at"
                  value={e.id ? localDate(e.starts_at) : ""}
                />
                <Field
                  label="Price"
                  name="price"
                  type="number"
                  min="0"
                  step=".01"
                  value={e.price}
                />
                {!e.id && (
                  <Field label="Seats" name="seats" type="number" min="0" />
                )}
              </>
            ) : (
              <>
                <h3>{e.name}</h3>
                {action === "Book tickets" ? (
                  <Field
                    label={"Tickets · " + money(e.price) + " each"}
                    name="tickets"
                    type="number"
                    value={1}
                    min={1}
                    max={e.seats}
                  />
                ) : action === "Add seats" ? (
                  <Field
                    label="Additional seats"
                    name="seats"
                    type="number"
                    min="1"
                  />
                ) : (
                  <p>Are you sure you want to {action.toLowerCase()}?</p>
                )}
              </>
            )}
            {warning}
            <button disabled={busy}>Confirm</button>
          </form>
        </dialog>
      )}
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
