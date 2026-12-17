import { useEffect, useRef } from "react";
import type { ConversationSummaryDTO } from "../types/api";
import { formatLocalDateTime } from "../utils/format";
import { CloseIcon, PlusIcon, SlidersIcon, TrashIcon } from "./Icons";
import styles from "./Sidebar.module.css";

interface SidebarProps {
  conversations: ConversationSummaryDTO[];
  activeConversationId: string | null;
  pendingConversationId: string | null;
  hasMore: boolean;
  loadingList: boolean;
  isDrawerOpen: boolean;
  onCloseDrawer: () => void;
  onNewChat: () => void;
  onSelectConversation: (id: string) => void;
  onRequestDelete: (conversation: ConversationSummaryDTO, trigger: HTMLButtonElement) => void;
  onLoadMore: () => void;
  onOpenSettings: (trigger: HTMLButtonElement) => void;
}

export function Sidebar({
  conversations,
  activeConversationId,
  pendingConversationId,
  hasMore,
  loadingList,
  isDrawerOpen,
  onCloseDrawer,
  onNewChat,
  onSelectConversation,
  onRequestDelete,
  onLoadMore,
  onOpenSettings,
}: SidebarProps) {
  const closeButtonRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (!isDrawerOpen) {
      return;
    }
    closeButtonRef.current?.focus();
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onCloseDrawer();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isDrawerOpen, onCloseDrawer]);

  return (
    <>
      {isDrawerOpen && (
        <button
          type="button"
          className={`${styles.backdrop} ${styles.backdropVisible}`}
          aria-label="Tutup panel samping"
          onClick={onCloseDrawer}
        />
      )}
      <aside
        id="conversation-sidebar"
        className={`${styles.sidebar} ${isDrawerOpen ? styles.sidebarOpen : ""}`}
        aria-label="Riwayat percakapan"
      >
        <div className={styles.topBar}>
          <span className={styles.brand}>Asisten KUHP</span>
          <button
            ref={closeButtonRef}
            type="button"
            className={styles.closeButton}
            aria-label="Tutup daftar percakapan"
            onClick={onCloseDrawer}
          >
            <CloseIcon />
          </button>
        </div>

        <button
          type="button"
          className={styles.newChatButton}
          onClick={() => {
            onNewChat();
            onCloseDrawer();
          }}
        >
          <PlusIcon size={15} />
          <span>Chat baru</span>
        </button>

        <nav className={styles.listSection} aria-label="Daftar percakapan tersimpan">
          {conversations.length === 0 ? (
            <p className={styles.emptyList}>
              {loadingList ? "Memuat riwayat..." : "Belum ada percakapan tersimpan."}
            </p>
          ) : (
            conversations.map((conv) => {
              const isActive = conv.id === activeConversationId;
              const isBusy = conv.id === pendingConversationId;
              return (
                <div
                  key={conv.id}
                  className={`${styles.convRow} ${isActive ? styles.convRowActive : ""}`}
                >
                  <button
                    type="button"
                    className={styles.convSelect}
                    aria-current={isActive ? "page" : undefined}
                    onClick={() => {
                      onSelectConversation(conv.id);
                      onCloseDrawer();
                    }}
                  >
                    <span className={styles.convTitle}>{conv.title}</span>
                    <span className={styles.convMeta}>{formatLocalDateTime(conv.updated_at)}</span>
                  </button>
                  <button
                    type="button"
                    className={styles.deleteButton}
                    aria-label={`Hapus percakapan ${conv.title}`}
                    title={isBusy ? "Tidak dapat dihapus saat sedang diproses" : "Hapus percakapan"}
                    disabled={isBusy}
                    onClick={(event) => onRequestDelete(conv, event.currentTarget)}
                  >
                    <TrashIcon />
                  </button>
                </div>
              );
            })
          )}

          {hasMore && (
            <button
              type="button"
              className={styles.loadMoreButton}
              disabled={loadingList}
              onClick={onLoadMore}
            >
              {loadingList ? "Memuat..." : "Muat lebih banyak"}
            </button>
          )}
        </nav>

        <div className={styles.footer}>
          <button
            type="button"
            className={styles.settingsButton}
            onClick={(event) => onOpenSettings(event.currentTarget)}
          >
            <SlidersIcon />
            <span>Pengaturan & Info</span>
          </button>
          <p className={styles.privacyNote}>
            Riwayat tersimpan lokal di perangkat ini tanpa login.
          </p>
        </div>
      </aside>
    </>
  );
}
