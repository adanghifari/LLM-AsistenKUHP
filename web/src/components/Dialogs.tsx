import { useEffect, useRef } from "react";
import type { ThemePreference } from "../theme";
import type { ConversationSummaryDTO, HealthDTO } from "../types/api";
import { COMPONENT_STATUS_LABELS, MODE_LABELS } from "../utils/format";
import { CloseIcon } from "./Icons";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "./ui/Select";
import styles from "./Dialogs.module.css";

interface ConfirmDeleteDialogProps {
  conversation: ConversationSummaryDTO | null;
  deleting: boolean;
  errorMessage: string | null;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmDeleteDialog({
  conversation,
  deleting,
  errorMessage,
  onConfirm,
  onCancel,
}: ConfirmDeleteDialogProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) {
      return;
    }
    if (conversation && !dialog.open) {
      dialog.showModal();
    } else if (!conversation && dialog.open) {
      dialog.close();
    }
  }, [conversation]);

  return (
    <dialog
      ref={dialogRef}
      className={styles.dialog}
      aria-labelledby="delete-dialog-title"
      onCancel={(event) => {
        event.preventDefault();
        if (!deleting) {
          onCancel();
        }
      }}
      onClick={(event) => {
        if (event.target === dialogRef.current && !deleting) {
          onCancel();
        }
      }}
    >
      <div className={styles.header}>
        <h2 id="delete-dialog-title" className={styles.title}>
          Hapus percakapan?
        </h2>
        <button
          type="button"
          className={styles.closeBtn}
          aria-label="Tutup dialog hapus"
          disabled={deleting}
          onClick={onCancel}
        >
          <CloseIcon />
        </button>
      </div>

      <div className={styles.body}>
        <p>
          Percakapan <strong>{conversation?.title ?? ""}</strong> beserta seluruh pesan di dalamnya
          akan dihapus permanen dari database lokal aplikasi.
        </p>
        {errorMessage && (
          <div className={styles.errorNote} role="alert">
            {errorMessage}
          </div>
        )}
      </div>

      <div className={styles.actions}>
        <button
          type="button"
          className={styles.cancelBtn}
          disabled={deleting}
          onClick={onCancel}
        >
          Batal
        </button>
        <button
          type="button"
          className={styles.dangerBtn}
          disabled={deleting}
          onClick={onConfirm}
        >
          {deleting ? "Menghapus..." : "Hapus"}
        </button>
      </div>
    </dialog>
  );
}

interface SettingsDialogProps {
  isOpen: boolean;
  theme: ThemePreference;
  onThemeChange: (theme: ThemePreference) => void;
  health: HealthDTO | null;
  onRefreshHealth: () => void;
  onClose: () => void;
}

export function SettingsDialog({
  isOpen,
  theme,
  onThemeChange,
  health,
  onRefreshHealth,
  onClose,
}: SettingsDialogProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) {
      return;
    }
    if (isOpen && !dialog.open) {
      dialog.showModal();
    } else if (!isOpen && dialog.open) {
      dialog.close();
    }
  }, [isOpen]);

  return (
    <dialog
      ref={dialogRef}
      className={styles.dialog}
      aria-labelledby="settings-dialog-title"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClick={(event) => {
        if (event.target === dialogRef.current) {
          onClose();
        }
      }}
    >
      <div className={styles.header}>
        <h2 id="settings-dialog-title" className={styles.title}>
          Pengaturan & Info Lokal
        </h2>
        <button
          type="button"
          className={styles.closeBtn}
          aria-label="Tutup dialog pengaturan"
          onClick={onClose}
        >
          <CloseIcon />
        </button>
      </div>

      <div className={styles.body}>
        <div className={styles.field}>
          <span id="settings-theme-label" className={styles.label}>
            Tema tampilan (disimpan per browser)
          </span>
          <Select
            value={theme}
            onValueChange={(value) => onThemeChange(value as ThemePreference)}
          >
            <SelectTrigger
              id="settings-theme-select"
              variant="field"
              aria-labelledby="settings-theme-label"
            >
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="system">Ikuti sistem</SelectItem>
              <SelectItem value="light">Terang</SelectItem>
              <SelectItem value="dark">Gelap</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className={styles.statusBox}>
          <strong>Status layanan lokal</strong>
          {health ? (
            <>
              <span>Database: {COMPONENT_STATUS_LABELS[health.components.database]}</span>
              <span>Retrieval: {COMPONENT_STATUS_LABELS[health.components.retrieval]}</span>
              <span>Model LLM: {COMPONENT_STATUS_LABELS[health.components.model]}</span>
              <span>Snapshot: {health.snapshot_date ?? "belum dimuat"}</span>
              <span>
                Mode tersedia:{" "}
                {health.available_modes.length > 0
                  ? health.available_modes.map((m) => MODE_LABELS[m]).join(", ")
                  : "belum ada"}
              </span>
            </>
          ) : (
            <span>Status health belum terbaca.</span>
          )}
        </div>

        <p>
          Riwayat percakapan disimpan di SQLite lokal server (<code>var/chat.sqlite3</code>) tanpa
          login dan tanpa enkripsi aplikasi. Akses demo dibatasi ke alamat lokal{" "}
          <code>127.0.0.1</code>. Jangan memasukkan data pribadi atau berkas perkara nyata.
        </p>
      </div>

      <div className={styles.actions}>
        <button type="button" className={styles.cancelBtn} onClick={onRefreshHealth}>
          Periksa health
        </button>
        <button type="button" className={styles.primaryBtn} onClick={onClose}>
          Selesai
        </button>
      </div>
    </dialog>
  );
}
