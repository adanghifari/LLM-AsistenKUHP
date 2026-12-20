import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiClientError,
  createConversation,
  deleteConversation,
  fetchConversationDetail,
  fetchConversations,
  fetchHealth,
  fetchTurn,
  submitTurn,
} from "./api/client";
import styles from "./App.module.css";
import { Composer } from "./components/Composer";
import { ConfirmDeleteDialog, SettingsDialog } from "./components/Dialogs";
import { MenuIcon } from "./components/Icons";
import { MessageList } from "./components/MessageList";
import { Sidebar } from "./components/Sidebar";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "./components/ui/Select";
import { applyTheme, readThemePreference, type ThemePreference } from "./theme";
import type {
  ConversationSummaryDTO,
  HealthDTO,
  MessageDTO,
  Mode,
  TurnDTO,
} from "./types/api";
import { MODE_LABELS, generateUuid } from "./utils/format";

const POLL_BACKOFF_MS = [1000, 2000, 4000, 10000] as const;
const PROMPT_SUGGESTIONS = [
  "Apa isi Pasal 492?",
  "Apa beda pencurian dan penggelapan?",
  "Ketentuan tindak pidana pembunuhan",
] as const;

interface PendingSubmission {
  key: string;
  conversationRequestId: string;
  turnRequestId: string;
  targetConversationId: string | null;
}

function readChatQueryId(): string | null {
  const value = new URLSearchParams(window.location.search).get("chat");
  return value && value.trim() ? value.trim() : null;
}

function writeChatQueryId(conversationId: string | null, replace: boolean = false): void {
  const url = new URL(window.location.href);
  if (conversationId) {
    url.searchParams.set("chat", conversationId);
  } else {
    url.searchParams.delete("chat");
  }
  const next = `${url.pathname}${url.search}`;
  if (replace) {
    window.history.replaceState(null, "", next);
  } else {
    window.history.pushState(null, "", next);
  }
}

function pickDefaultMode(available: Mode[]): Mode | null {
  if (available.includes("finetuned")) {
    return "finetuned";
  }
  if (available.includes("base")) {
    return "base";
  }
  if (available.includes("source_only")) {
    return "source_only";
  }
  return null;
}

export default function App() {
  const [theme, setTheme] = useState<ThemePreference>(() => readThemePreference());
  const [health, setHealth] = useState<HealthDTO | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [selectedMode, setSelectedMode] = useState<Mode | null>(null);

  const [conversations, setConversations] = useState<ConversationSummaryDTO[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [loadingList, setLoadingList] = useState<boolean>(true);

  const [activeConversationId, setActiveConversationId] = useState<string | null>(() =>
    readChatQueryId(),
  );
  const [activeTitle, setActiveTitle] = useState<string>("Chat baru");
  const [messages, setMessages] = useState<MessageDTO[]>([]);
  const [activeTurn, setActiveTurn] = useState<TurnDTO | null>(null);
  const [loadingDetail, setLoadingDetail] = useState<boolean>(() => readChatQueryId() !== null);

  const [draft, setDraft] = useState<string>("");
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [bannerError, setBannerError] = useState<string | null>(null);
  const [pollNotice, setPollNotice] = useState<string | null>(null);

  const [isDrawerOpen, setIsDrawerOpen] = useState<boolean>(false);
  const [isNarrowViewport, setIsNarrowViewport] = useState<boolean>(() =>
    typeof window !== "undefined" ? window.matchMedia("(max-width: 1023px)").matches : false,
  );
  const [deleteTarget, setDeleteTarget] = useState<ConversationSummaryDTO | null>(null);
  const [deleting, setDeleting] = useState<boolean>(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [settingsOpen, setSettingsOpen] = useState<boolean>(false);

  const pendingSubmissionRef = useRef<PendingSubmission | null>(null);
  const workspaceRef = useRef<HTMLDivElement | null>(null);
  const scrollAreaRef = useRef<HTMLDivElement | null>(null);
  const nearBottomRef = useRef<boolean>(true);
  const prevCountRef = useRef<number>(0);
  const prevConversationKeyRef = useRef<string | null>(activeConversationId);
  const wasDrawerOpenRef = useRef<boolean>(false);
  const drawerTriggerRef = useRef<HTMLButtonElement | null>(null);
  const deleteTriggerRef = useRef<HTMLButtonElement | null>(null);
  const settingsTriggerRef = useRef<HTMLButtonElement | null>(null);

  const availableModes = health?.available_modes ?? [];
  const effectiveMode: Mode | null =
    selectedMode && availableModes.includes(selectedMode)
      ? selectedMode
      : pickDefaultMode(availableModes);

  useEffect(() => {
    applyTheme(theme);
    if (theme !== "system") {
      return;
    }
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const listener = () => applyTheme("system");
    media.addEventListener("change", listener);
    return () => media.removeEventListener("change", listener);
  }, [theme]);

  useEffect(() => {
    const media = window.matchMedia("(max-width: 1023px)");
    const update = () => setIsNarrowViewport(media.matches);
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    const el = workspaceRef.current;
    if (el) {
      el.inert = isDrawerOpen && isNarrowViewport;
    }
    if (wasDrawerOpenRef.current && !isDrawerOpen) {
      drawerTriggerRef.current?.focus();
    }
    wasDrawerOpenRef.current = isDrawerOpen;
  }, [isDrawerOpen, isNarrowViewport]);

  const handleScroll = () => {
    const el = scrollAreaRef.current;
    if (!el) {
      return;
    }
    nearBottomRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
  };

  useEffect(() => {
    if (prevConversationKeyRef.current !== activeConversationId) {
      prevConversationKeyRef.current = activeConversationId;
      nearBottomRef.current = true;
      prevCountRef.current = 0;
    }
  }, [activeConversationId]);

  useEffect(() => {
    const el = scrollAreaRef.current;
    if (!el) {
      return;
    }
    const grew = messages.length > prevCountRef.current;
    prevCountRef.current = messages.length;
    if (nearBottomRef.current && (grew || activeTurn?.state === "pending")) {
      el.scrollTop = el.scrollHeight;
    }
  }, [activeConversationId, messages.length, activeTurn?.state]);

  const refreshHealth = useCallback((signal?: AbortSignal) => {
    return fetchHealth(signal)
      .then((data) => {
        setHealth(data);
        setHealthError(null);
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") {
          return;
        }
        setHealthError("Tidak dapat menghubungi backend lokal untuk memeriksa kesiapan.");
      });
  }, []);

  const refreshConversations = useCallback((signal?: AbortSignal) => {
    return fetchConversations(30, null, signal)
      .then((data) => {
        setConversations(data.items);
        setNextCursor(data.next_cursor);
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") {
          return;
        }
        setBannerError(
          error instanceof ApiClientError
            ? error.message
            : "Gagal memuat daftar percakapan.",
        );
      })
      .finally(() => {
        if (!signal?.aborted) {
          setLoadingList(false);
        }
      });
  }, []);

  const loadConversation = useCallback(
    (conversationId: string, signal?: AbortSignal) => {
      return fetchConversationDetail(conversationId, signal)
        .then((detail) => {
          setActiveTitle(detail.title);
          setMessages(detail.messages);
          setActiveTurn(detail.active_turn);
          setPollNotice(null);
        })
        .catch((error: unknown) => {
          if (error instanceof DOMException && error.name === "AbortError") {
            return;
          }
          if (error instanceof ApiClientError && error.status === 404) {
            setActiveConversationId(null);
            setActiveTitle("Chat baru");
            setMessages([]);
            setActiveTurn(null);
            writeChatQueryId(null, true);
            setBannerError("Percakapan tidak ditemukan atau sudah dihapus.");
            void refreshConversations();
            return;
          }
          setBannerError(
            error instanceof ApiClientError
              ? error.message
              : "Gagal memuat detail percakapan.",
          );
        })
        .finally(() => {
          if (!signal?.aborted) {
            setLoadingDetail(false);
          }
        });
    },
    [refreshConversations],
  );

  useEffect(() => {
    const controller = new AbortController();
    void refreshHealth(controller.signal);
    void refreshConversations(controller.signal);
    return () => controller.abort();
  }, [refreshHealth, refreshConversations]);

  useEffect(() => {
    if (!activeConversationId) {
      return;
    }
    const controller = new AbortController();
    void loadConversation(activeConversationId, controller.signal);
    return () => controller.abort();
  }, [activeConversationId, loadConversation]);

  useEffect(() => {
    const onPopState = () => {
      const nextId = readChatQueryId();
      setBannerError(null);
      setPollNotice(null);
      if (nextId === null) {
        setActiveConversationId(null);
        setActiveTitle("Chat baru");
        setMessages([]);
        setActiveTurn(null);
        setLoadingDetail(false);
      } else {
        setMessages([]);
        setActiveTurn(null);
        setActiveTitle("Memuat...");
        setLoadingDetail(true);
        setActiveConversationId(nextId);
      }
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  const pollingTurnId = activeTurn?.state === "pending" ? activeTurn.id : null;
  useEffect(() => {
    if (!activeConversationId || !pollingTurnId) {
      return;
    }

    let cancelled = false;
    let timerId: number | null = null;
    let controller = new AbortController();
    let networkFailures = 0;

    const scheduleNext = (delayMs: number) => {
      timerId = window.setTimeout(() => {
        void pollOnce();
      }, delayMs);
    };

    const pollOnce = async () => {
      if (cancelled) {
        return;
      }
      controller = new AbortController();
      try {
        const turn = await fetchTurn(pollingTurnId, controller.signal);
        if (cancelled) {
          return;
        }
        const recoveredFromDrop = networkFailures > 0;
        networkFailures = 0;
        if (recoveredFromDrop) {
          setPollNotice(null);
          void loadConversation(activeConversationId);
        }
        if (turn.state === "pending") {
          setActiveTurn(turn);
          scheduleNext(POLL_BACKOFF_MS[0]);
        } else {
          setActiveTurn(null);
          await loadConversation(activeConversationId);
          void refreshConversations();
          void refreshHealth();
        }
      } catch (error) {
        if (cancelled || (error instanceof DOMException && error.name === "AbortError")) {
          return;
        }
        if (error instanceof ApiClientError && error.isNetworkError) {
          networkFailures += 1;
          const idx = Math.min(networkFailures - 1, POLL_BACKOFF_MS.length - 1);
          setPollNotice("Koneksi terputus saat memantau jawaban. Mencoba terhubung kembali...");
          scheduleNext(POLL_BACKOFF_MS[idx]);
        } else {
          setActiveTurn(null);
          setBannerError(
            error instanceof ApiClientError
              ? error.message
              : "Gagal memantau status pemrosesan.",
          );
          void loadConversation(activeConversationId);
          void refreshHealth();
        }
      }
    };

    scheduleNext(POLL_BACKOFF_MS[0]);

    return () => {
      cancelled = true;
      if (timerId !== null) {
        window.clearTimeout(timerId);
      }
      controller.abort();
    };
  }, [activeConversationId, pollingTurnId, loadConversation, refreshConversations, refreshHealth]);

  const handleNewChat = () => {
    pendingSubmissionRef.current = null;
    setBannerError(null);
    setPollNotice(null);
    setActiveConversationId(null);
    setActiveTitle("Chat baru");
    setMessages([]);
    setActiveTurn(null);
    setLoadingDetail(false);
    writeChatQueryId(null);
  };

  const handleSelectConversation = (conversationId: string) => {
    if (conversationId === activeConversationId) {
      return;
    }
    pendingSubmissionRef.current = null;
    setBannerError(null);
    setPollNotice(null);
    setMessages([]);
    setActiveTurn(null);
    setActiveTitle("Memuat...");
    setLoadingDetail(true);
    setActiveConversationId(conversationId);
    writeChatQueryId(conversationId);
  };

  const handleLoadMore = async () => {
    if (!nextCursor || loadingList) {
      return;
    }
    setLoadingList(true);
    try {
      const page = await fetchConversations(30, nextCursor);
      setConversations((prev) => {
        const seen = new Set(prev.map((item) => item.id));
        const merged = [...prev];
        for (const item of page.items) {
          if (!seen.has(item.id)) {
            merged.push(item);
          }
        }
        return merged;
      });
      setNextCursor(page.next_cursor);
    } catch (error) {
      setBannerError(
        error instanceof ApiClientError
          ? error.message
          : "Gagal memuat daftar percakapan berikutnya.",
      );
    } finally {
      setLoadingList(false);
    }
  };

  const handleSubmit = async () => {
    const trimmed = draft.trim();
    if (!trimmed || submitting || activeTurn?.state === "pending" || !effectiveMode) {
      return;
    }

    setBannerError(null);
    setSubmitting(true);

    const draftKey = `${activeConversationId ?? "new"}::${effectiveMode}::${trimmed}`;
    if (pendingSubmissionRef.current?.key !== draftKey) {
      pendingSubmissionRef.current = {
        key: draftKey,
        conversationRequestId: generateUuid(),
        turnRequestId: generateUuid(),
        targetConversationId: activeConversationId,
      };
    }

    const pendingReq = pendingSubmissionRef.current;

    try {
      let convId = pendingReq.targetConversationId;
      if (!convId) {
        const created = await createConversation(pendingReq.conversationRequestId);
        convId = created.id;
        pendingReq.targetConversationId = convId;
        setActiveConversationId(convId);
        setActiveTitle(created.title);
        writeChatQueryId(convId, true);
        setConversations((prev) => {
          if (prev.some((item) => item.id === created.id)) {
            return prev;
          }
          return [created, ...prev];
        });
      }

      const turn = await submitTurn(
        convId,
        pendingReq.turnRequestId,
        trimmed,
        effectiveMode,
      );

      pendingSubmissionRef.current = null;
      setDraft("");
      setActiveTurn(turn.state === "pending" ? turn : null);
      await loadConversation(convId);
      void refreshConversations();
      void refreshHealth();
    } catch (error) {
      if (error instanceof ApiClientError) {
        setBannerError(error.message);
        if (error.status === 503 || error.status === 409) {
          void refreshHealth();
        }
      } else {
        setBannerError("Gagal mengirim pertanyaan ke server lokal.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget || deleting) {
      return;
    }
    setDeleting(true);
    setDeleteError(null);
    try {
      await deleteConversation(deleteTarget.id);
      const removedId = deleteTarget.id;
      setConversations((prev) => prev.filter((item) => item.id !== removedId));
      setDeleteTarget(null);
      if (activeConversationId === removedId) {
        pendingSubmissionRef.current = null;
        setActiveConversationId(null);
        setActiveTitle("Chat baru");
        setMessages([]);
        setActiveTurn(null);
        writeChatQueryId(null, true);
      }
      deleteTriggerRef.current?.focus();
    } catch (error) {
      setDeleteError(
        error instanceof ApiClientError
          ? error.message
          : "Gagal menghapus percakapan.",
      );
    } finally {
      setDeleting(false);
    }
  };

  const handleCloseDrawer = useCallback(() => {
    setIsDrawerOpen(false);
  }, []);

  const composerDisabled =
    !health?.ready ||
    effectiveMode === null ||
    activeTurn?.state === "pending" ||
    Boolean(health?.inference_busy);

  const showEmptyHero = !loadingDetail && messages.length === 0 && activeConversationId === null;

  return (
    <div className={styles.layout}>
      <Sidebar
        conversations={conversations}
        activeConversationId={activeConversationId}
        pendingConversationId={activeTurn?.state === "pending" ? activeConversationId : null}
        hasMore={nextCursor !== null}
        loadingList={loadingList}
        isDrawerOpen={isDrawerOpen}
        onCloseDrawer={handleCloseDrawer}
        onNewChat={handleNewChat}
        onSelectConversation={handleSelectConversation}
        onRequestDelete={(conv, trigger) => {
          deleteTriggerRef.current = trigger;
          setDeleteError(null);
          setDeleteTarget(conv);
        }}
        onLoadMore={() => void handleLoadMore()}
        onOpenSettings={(trigger) => {
          settingsTriggerRef.current = trigger;
          setSettingsOpen(true);
        }}
      />

      <div ref={workspaceRef} className={styles.workspace}>
        <div
          ref={scrollAreaRef}
          className={styles.scrollArea}
          tabIndex={0}
          aria-label="Riwayat pesan percakapan"
          onScroll={handleScroll}
        >
          <div className={styles.topChrome}>
            <header className={styles.header}>
              <div className={styles.headerLeft}>
                <button
                  ref={drawerTriggerRef}
                  type="button"
                  className={styles.menuButton}
                  aria-label="Buka daftar percakapan"
                  aria-expanded={isDrawerOpen}
                  aria-controls="conversation-sidebar"
                  onClick={() => setIsDrawerOpen(true)}
                >
                  <MenuIcon />
                </button>
                <h2 className={styles.chatTitle}>{activeTitle}</h2>
              </div>

              <div className={styles.headerRight}>
                <span id="mode-select-label" className={styles.modeLabel}>
                  Mode
                </span>
                <Select
                  value={effectiveMode ?? ""}
                  disabled={availableModes.length === 0 || activeTurn?.state === "pending"}
                  onValueChange={(value) => setSelectedMode(value as Mode)}
                >
                  <SelectTrigger
                    id="mode-select"
                    variant="pill"
                    aria-label="Pilih mode jawaban"
                    aria-labelledby="mode-select-label"
                  >
                    <SelectValue placeholder="Belum ada mode siap" />
                  </SelectTrigger>
                  <SelectContent align="end">
                    {availableModes.map((mode) => (
                      <SelectItem key={mode} value={mode}>
                        {MODE_LABELS[mode]}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </header>

            {healthError && (
              <div className={`${styles.statusStrip} ${styles.statusError}`} role="alert">
                <div className={styles.bannerRow}>
                  <span>{healthError}</span>
                  <button
                    type="button"
                    className={styles.dismissBtn}
                    onClick={() => void refreshHealth()}
                  >
                    Periksa lagi
                  </button>
                </div>
              </div>
            )}

            {!healthError && health && !health.ready && (
              <div className={`${styles.statusStrip} ${styles.statusWarn}`} role="status">
                <div className={styles.bannerRow}>
                  <span>{health.message}</span>
                  <button
                    type="button"
                    className={styles.dismissBtn}
                    onClick={() => void refreshHealth()}
                  >
                    Segarkan status
                  </button>
                </div>
              </div>
            )}

            {!healthError && health?.ready && effectiveMode === "source_only" && (
              <div className={`${styles.statusStrip} ${styles.statusQuiet}`}>
                <div className={styles.bannerRow}>
                  <span>
                    Mode kandidat sumber aktif: menampilkan potongan pasal snapshot tanpa penilaian LLM.
                  </span>
                </div>
              </div>
            )}

            {pollNotice && (
              <div className={`${styles.statusStrip} ${styles.statusWarn}`} role="status">
                <div className={styles.bannerRow}>
                  <span>{pollNotice}</span>
                </div>
              </div>
            )}

            {bannerError && (
              <div className={`${styles.statusStrip} ${styles.statusError}`} role="alert">
                <div className={styles.bannerRow}>
                  <span>{bannerError}</span>
                  <button
                    type="button"
                    className={styles.dismissBtn}
                    onClick={() => setBannerError(null)}
                  >
                    Tutup
                  </button>
                </div>
              </div>
            )}
          </div>

          {showEmptyHero ? (
            <main className={styles.heroStage}>
              <div className={styles.heroHeadingGroup}>
                <h1 className={styles.heroTitle}>Asisten Hukum KUHP Lokal</h1>
                <p className={styles.heroSubtitle}>
                  UU 1/2023 &amp; UU 1/2026
                  {health?.snapshot_date ? ` · Snapshot ${health.snapshot_date}` : ""}
                  {" · Bersifat informatif dan bukan nasihat hukum pribadi"}
                </p>
              </div>

              <Composer
                variant="hero"
                draft={draft}
                onDraftChange={setDraft}
                onSubmit={() => void handleSubmit()}
                disabled={composerDisabled}
                submitting={submitting}
                suggestions={PROMPT_SUGGESTIONS}
                onPickSuggestion={(text) => setDraft(text)}
              />
            </main>
          ) : (
            <>
              <main className={styles.messageMain}>
                <MessageList
                  conversationKey={activeConversationId}
                  messages={messages}
                  activeTurn={activeTurn}
                  activeSnapshotDate={health?.snapshot_date ?? null}
                  loadingDetail={loadingDetail}
                />
              </main>

              <Composer
                variant="dock"
                draft={draft}
                onDraftChange={setDraft}
                onSubmit={() => void handleSubmit()}
                disabled={composerDisabled}
                submitting={submitting}
              />
            </>
          )}
        </div>
      </div>

      <ConfirmDeleteDialog
        conversation={deleteTarget}
        deleting={deleting}
        errorMessage={deleteError}
        onConfirm={() => void handleConfirmDelete()}
        onCancel={() => {
          setDeleteTarget(null);
          setDeleteError(null);
          deleteTriggerRef.current?.focus();
        }}
      />

      <SettingsDialog
        isOpen={settingsOpen}
        theme={theme}
        onThemeChange={setTheme}
        health={health}
        onRefreshHealth={() => void refreshHealth()}
        onClose={() => {
          setSettingsOpen(false);
          settingsTriggerRef.current?.focus();
        }}
      />
    </div>
  );
}
