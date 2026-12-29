import { useState, useRef } from "react";
import { AudioLines, ArrowUpRight } from "lucide-react";
import Voice from "./Voice";
import api from "./services/api";
import "./defense.css";

export function Practice({ summary }) {
  const total = summary.topics.reduce((s, t) => s + t.markers, 0);
  return (
    <div className="practice">
      <small>
        Project Defense · {new Date(summary.completed).toLocaleDateString()}
      </small>
      <h3>Practice summary</h3>
      <p>{total} of 10 discussion cues detected across five answers</p>
      {summary.topics.map((t) => (
        <div key={t.topic} className="cue">
          <strong>{t.topic}</strong>
          <progress max="2" value={t.markers} />
          <span>{t.markers}/2</span>
        </div>
      ))}
      <small>
        English keyword checks only. These counts cannot verify correctness,
        authorship or job suitability.
      </small>
    </div>
  );
}

export default function Defense({ project, apps, update, locked, lock }) {
  const [draft, type] = useState(""),
    [error, fail] = useState(""),
    [note, notice] = useState(""),
    [listening, setListening] = useState(false),
    [busy, wait] = useState(false);
  const focus = useRef(null);
  const d = project.defense;
  const last = d?.rows.at(-1);
  async function run(path, body, method = "POST") {
    if (locked || listening) return;
    wait(true);
    lock(true);
    fail("");
    notice("");
    try {
      const result = await api("/defense/" + project.id + path, method, body);
      update(result);
      type("");
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
      lock(false);
    }
  }
  return (
    <section className="defense">
      <div className="defhead">
        <AudioLines size={20} />
        Project Defense AI <small>Practice · 5 rounds</small>
      </div>
      {!d && (
        <>
          <h3>Walk Pip through your project</h3>
          <p>
            Practice explaining your decisions using evidence from this commit.
            Type or dictate in English. Answers are saved privately. Avoid
            secrets and personal information.
          </p>
          <button
            className="solid"
            disabled={locked}
            onClick={() => run("/start")}
          >
            Defend my project
          </button>
        </>
      )}
      {d?.current && (
        <>
          <div className="rounds" aria-hidden="true">
            {[0, 1, 2, 3, 4].map((n) => (
              <i key={n} className={n <= d.rows.length ? "lit" : ""} />
            ))}
          </div>
          {last && (
            <details>
              <summary>Previous feedback · {last.topic}</summary>
              <p>{last.coach || last.hint}</p>
            </details>
          )}
          <div aria-live="polite">
            <small>
              Question {d.rows.length + 1} of 5 · {d.current.topic}
            </small>
            <h3>{d.current.prompt.replace(
              (d.current.source.path === "project root" ? "" : d.current.source.path + " · " + d.current.source.skill + " — "), ""
            )}</h3>
            <a href={d.current.source.url} target="_blank" rel="noreferrer">
              {d.current.source.skill} · {d.current.source.path}{" "}
              <ArrowUpRight size={14} />
            </a>
          </div>
          <textarea
            aria-label="Your defense answer"
            ref={focus}
            rows={4}
            value={draft}
            readOnly={listening || busy}
            maxLength={1500}
            placeholder="Describe what you did, why, and one example…"
            onChange={(e) => type(e.target.value)}
          />
          <div className="defcontrols">
            <Voice
              limit={1500}
              text={draft}
              type={type}
              disabled={locked || draft.length >= 1500}
              listening={listening}
              setListening={setListening}
              notice={notice}
              focus={focus}
            />
            <small>{note || draft.length + " / 1500"}</small>
            <button
              className="solid"
              disabled={locked || listening || !draft.trim()}
              onClick={() =>
                run("/answer", {
                  session: d.session,
                  turn: d.rows.length,
                  answer: draft,
                })
              }
            >
              {busy
                ? "Pip is reviewing…"
                : d.rows.length === 4
                  ? "Finish interview"
                  : "Next question"}
            </button>
          </div>
          <small>
            Submitted answers save automatically. Local AI coaching when
            available, guided prompts otherwise.
          </small>
        </>
      )}
      {d?.summary && (
        <>
          <Practice summary={d.summary} />
          <details>
            <summary>Private answers and coaching</summary>
            {d.rows.map((r) => (
              <div className="roundreview" key={r.topic}>
                <strong>{r.topic}</strong>
                <p>{r.prompt}</p>
                <a href={r.source.url} target="_blank" rel="noreferrer">
                  {r.source.path} ↗
                </a>
                <blockquote>{r.answer}</blockquote>
                <b>{r.coach ? "Local AI feedback" : "Practice tip"}</b>
                <p>{r.coach || r.hint}</p>
              </div>
            ))}
          </details>
          <h4>Share the practice summary</h4>
          <p>
            Only the date, topics and cue counts are shared. Answers and
            coaching stay private.
          </p>
          {!project.shared.length && (
            <p>
              Share the project under Manage sharing below to enable this
              option.
            </p>
          )}
          {apps
            .filter((a) => project.shared.includes(a.id))
            .map((a) => {
              const shared = d.shared.includes(a.id);
              return (
                <div className="row" key={a.id}>
                  <span>
                    {a.job?.title} · {a.job?.company}
                  </span>
                  <button
                    disabled={locked}
                    onClick={() =>
                      run(
                        "/" + d.session + "/share/" + a.id,
                        { shared: !shared },
                        "PUT",
                      )
                    }
                  >
                    {shared ? "Revoke summary" : "Share summary"}
                  </button>
                </div>
              );
            })}
        </>
      )}
      {d && (
        <button
          disabled={locked || listening}
          onClick={() => {
            if (
              confirm(
                "Replace this interview, erase its answers and revoke all summary shares?",
              )
            )
              run("/start");
          }}
        >
          Restart interview
        </button>
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
