import * as React from "react";
import { CheckIcon, ChevronDownIcon } from "../Icons";
import styles from "./Select.module.css";

function joinClasses(...parts: Array<string | undefined | false>): string {
  return parts.filter(Boolean).join(" ");
}

interface OptionEntry {
  value: string;
  label: React.ReactNode;
  disabled?: boolean;
}

interface SelectContextValue {
  value: string;
  open: boolean;
  setOpen: React.Dispatch<React.SetStateAction<boolean>>;
  disabled: boolean;
  onValueChange?: (value: string) => void;
  highlightedIndex: number;
  setHighlightedIndex: React.Dispatch<React.SetStateAction<number>>;
  options: OptionEntry[];
  registerOption: (entry: OptionEntry) => () => void;
  triggerRef: React.RefObject<HTMLButtonElement | null>;
  listboxId: string;
}

const SelectContext = React.createContext<SelectContextValue | null>(null);

function useSelectContext(component: string): SelectContextValue {
  const ctx = React.useContext(SelectContext);
  if (!ctx) {
    throw new Error(`${component} must be used within <Select>`);
  }
  return ctx;
}

export interface SelectProps {
  value?: string;
  defaultValue?: string;
  onValueChange?: (value: string) => void;
  disabled?: boolean;
  children: React.ReactNode;
}

export function Select({
  value: controlledValue,
  defaultValue = "",
  onValueChange,
  disabled = false,
  children,
}: SelectProps) {
  const [uncontrolledValue, setUncontrolledValue] = React.useState(defaultValue);
  const value = controlledValue !== undefined ? controlledValue : uncontrolledValue;
  const [rawOpen, setOpen] = React.useState(false);
  const open = rawOpen && !disabled;
  const [highlightedIndex, setHighlightedIndex] = React.useState(-1);
  const [options, setOptions] = React.useState<OptionEntry[]>([]);
  const rootRef = React.useRef<HTMLDivElement | null>(null);
  const triggerRef = React.useRef<HTMLButtonElement | null>(null);
  const listboxId = React.useId();

  const handleSelect = React.useCallback(
    (next: string) => {
      if (controlledValue === undefined) {
        setUncontrolledValue(next);
      }
      onValueChange?.(next);
      setOpen(false);
      triggerRef.current?.focus();
    },
    [controlledValue, onValueChange],
  );

  const registerOption = React.useCallback((entry: OptionEntry) => {
    setOptions((prev) => {
      const idx = prev.findIndex((item) => item.value === entry.value);
      if (idx >= 0) {
        const next = [...prev];
        next[idx] = entry;
        return next;
      }
      return [...prev, entry];
    });
    return () => {
      setOptions((prev) => prev.filter((item) => item.value !== entry.value));
    };
  }, []);

  React.useEffect(() => {
    if (!open) {
      return;
    }
    const onPointerDown = (event: PointerEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        setOpen(false);
        triggerRef.current?.focus();
      }
    };
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown, true);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown, true);
    };
  }, [open]);

  const ctx = React.useMemo<SelectContextValue>(
    () => ({
      value,
      open,
      setOpen,
      disabled,
      onValueChange: handleSelect,
      highlightedIndex,
      setHighlightedIndex,
      options,
      registerOption,
      triggerRef,
      listboxId,
    }),
    [
      value,
      open,
      disabled,
      handleSelect,
      highlightedIndex,
      options,
      registerOption,
      listboxId,
    ],
  );

  return (
    <SelectContext.Provider value={ctx}>
      <div ref={rootRef} className={styles.root}>
        {children}
      </div>
    </SelectContext.Provider>
  );
}

export interface SelectValueProps {
  placeholder?: string;
}

export function SelectValue({ placeholder = "" }: SelectValueProps) {
  const { value, options } = useSelectContext("SelectValue");
  const match = options.find((item) => item.value === value);
  return <>{match ? match.label : placeholder}</>;
}

export interface SelectTriggerProps
  extends Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, "type"> {
  variant?: "pill" | "field";
}

export const SelectTrigger = React.forwardRef<HTMLButtonElement, SelectTriggerProps>(
  ({ className, children, variant = "field", onKeyDown, ...props }, ref) => {
    const {
      open,
      setOpen,
      disabled,
      options,
      value,
      highlightedIndex,
      setHighlightedIndex,
      onValueChange,
      triggerRef,
      listboxId,
    } = useSelectContext("SelectTrigger");

    const setMergedRef = React.useCallback(
      (node: HTMLButtonElement | null) => {
        triggerRef.current = node;
        if (typeof ref === "function") {
          ref(node);
        } else if (ref) {
          ref.current = node;
        }
      },
      [ref, triggerRef],
    );

    const openWithSelection = () => {
      const idx = options.findIndex((item) => item.value === value && !item.disabled);
      const firstEnabled = options.findIndex((item) => !item.disabled);
      setHighlightedIndex(idx >= 0 ? idx : firstEnabled);
      setOpen(true);
    };

    const moveHighlight = (delta: number) => {
      if (options.length === 0) return;
      let next = highlightedIndex;
      for (let step = 0; step < options.length; step++) {
        next = (next + delta + options.length) % options.length;
        if (!options[next]?.disabled) {
          setHighlightedIndex(next);
          return;
        }
      }
    };

    const handleKeyDown = (event: React.KeyboardEvent<HTMLButtonElement>) => {
      onKeyDown?.(event);
      if (event.defaultPrevented || disabled) return;

      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        if (!open) {
          openWithSelection();
        } else {
          moveHighlight(event.key === "ArrowDown" ? 1 : -1);
        }
      } else if (event.key === "Home" && open) {
        event.preventDefault();
        const first = options.findIndex((item) => !item.disabled);
        if (first >= 0) setHighlightedIndex(first);
      } else if (event.key === "End" && open) {
        event.preventDefault();
        for (let i = options.length - 1; i >= 0; i--) {
          if (!options[i]?.disabled) {
            setHighlightedIndex(i);
            break;
          }
        }
      } else if ((event.key === "Enter" || event.key === " ") && open) {
        event.preventDefault();
        const chosen = options[highlightedIndex];
        if (chosen && !chosen.disabled) {
          onValueChange?.(chosen.value);
        }
      }
    };

    return (
      <button
        ref={setMergedRef}
        type="button"
        role="combobox"
        aria-expanded={open}
        aria-controls={listboxId}
        aria-haspopup="listbox"
        disabled={disabled}
        data-state={open ? "open" : "closed"}
        data-disabled={disabled ? "" : undefined}
        data-variant={variant}
        className={joinClasses(
          styles.trigger,
          variant === "pill" ? styles.triggerPill : styles.triggerField,
          className,
        )}
        onClick={() => {
          if (disabled) return;
          if (open) {
            setOpen(false);
          } else {
            openWithSelection();
          }
        }}
        onKeyDown={handleKeyDown}
        {...props}
      >
        <span className={styles.triggerValue}>{children}</span>
        <span className={styles.chevron} aria-hidden="true">
          <ChevronDownIcon size={14} />
        </span>
      </button>
    );
  },
);
SelectTrigger.displayName = "SelectTrigger";

export interface SelectContentProps extends React.HTMLAttributes<HTMLDivElement> {
  align?: "start" | "end";
}

export function SelectContent({
  className,
  children,
  align = "start",
  ...props
}: SelectContentProps) {
  const { open, listboxId } = useSelectContext("SelectContent");
  return (
    <div
      id={listboxId}
      role="listbox"
      hidden={!open}
      data-state={open ? "open" : "closed"}
      className={joinClasses(
        styles.content,
        align === "end" ? styles.alignEnd : styles.alignStart,
        className,
      )}
      {...props}
    >
      <div className={styles.viewport}>{children}</div>
    </div>
  );
}

export interface SelectItemProps {
  value: string;
  disabled?: boolean;
  className?: string;
  children: React.ReactNode;
}

export function SelectItem({
  value,
  disabled = false,
  className,
  children,
}: SelectItemProps) {
  const {
    value: selectedValue,
    onValueChange,
    registerOption,
    options,
    highlightedIndex,
    setHighlightedIndex,
  } = useSelectContext("SelectItem");

  React.useEffect(() => {
    return registerOption({ value, label: children, disabled });
  }, [registerOption, value, children, disabled]);

  const index = options.findIndex((item) => item.value === value);
  const isSelected = selectedValue === value;
  const isHighlighted = index >= 0 && index === highlightedIndex;

  return (
    <div
      role="option"
      aria-selected={isSelected}
      aria-disabled={disabled || undefined}
      data-state={isSelected ? "checked" : "unchecked"}
      data-highlighted={isHighlighted ? "" : undefined}
      data-disabled={disabled ? "" : undefined}
      className={joinClasses(styles.item, className)}
      onMouseEnter={() => {
        if (!disabled && index >= 0) {
          setHighlightedIndex(index);
        }
      }}
      onClick={() => {
        if (!disabled) {
          onValueChange?.(value);
        }
      }}
    >
      <span className={styles.itemIndicatorSlot} aria-hidden="true">
        {isSelected && <CheckIcon size={14} />}
      </span>
      <span>{children}</span>
    </div>
  );
}
