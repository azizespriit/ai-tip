"use client";

import * as React from "react";
import { motion, AnimatePresence } from "motion/react";
import { cn } from "@/lib/utils";

interface FloatingInputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  icon?: React.ReactNode;
  error?: string;
  touched?: boolean;
}

const FloatingInput = React.forwardRef<HTMLInputElement, FloatingInputProps>(
  ({ label, icon, error, touched, className, id, ...props }, ref) => {
    const [focused, setFocused] = React.useState(false);
    const hasValue = Boolean(props.value || props.defaultValue);
    const isActive = focused || hasValue;
    const generatedId = React.useId();
    const inputId = id ?? generatedId;
    const errorId = `${inputId}-error`;
    const hasError = Boolean(error) && touched !== false;

    return (
      <div className="space-y-1">
        <motion.div
          className={cn(
            "relative flex items-center rounded-lg border bg-card transition-colors",
            focused && !hasError
              ? "border-ring ring-2 ring-ring/30"
              : hasError
                ? "border-destructive ring-2 ring-destructive/20"
                : "border-input hover:border-ring/50",
            className,
          )}
          animate={hasError ? { x: [0, -6, 6, -4, 4, -2, 2, 0] } : { x: 0 }}
          transition={{ duration: 0.45, ease: "easeInOut" }}
        >
          {icon && (
            <div
              className={cn(
                "pointer-events-none pl-3 text-muted-foreground transition-colors",
                focused && !hasError && "text-foreground",
                hasError && "text-destructive",
              )}
            >
              {icon}
            </div>
          )}

          <div className="relative flex-1">
            <input
              ref={ref}
              id={inputId}
              className={cn(
                "peer h-12 w-full bg-transparent px-3 pt-4 pb-1 text-sm text-foreground outline-none placeholder-transparent",
                icon && "pl-2",
              )}
              placeholder={label}
              aria-invalid={hasError || undefined}
              aria-describedby={hasError ? errorId : undefined}
              onFocus={(e) => {
                setFocused(true);
                props.onFocus?.(e);
              }}
              onBlur={(e) => {
                setFocused(false);
                props.onBlur?.(e);
              }}
              {...props}
            />
            <motion.label
              htmlFor={inputId}
              className={cn(
                "pointer-events-none absolute left-3 origin-top-left select-none font-medium transition-colors",
                icon && "left-2",
                hasError
                  ? "text-destructive"
                  : isActive
                    ? "text-foreground"
                    : "text-muted-foreground",
              )}
              animate={{
                y: isActive ? 6 : 14,
                scale: isActive ? 0.75 : 1,
              }}
              transition={{ type: "spring", stiffness: 300, damping: 25 }}
            >
              {label}
            </motion.label>
          </div>
        </motion.div>

        <AnimatePresence mode="wait">
          {hasError && (
            <motion.p
              id={errorId}
              role="alert"
              className="px-1 text-xs font-medium text-destructive"
              initial={{ opacity: 0, y: -4 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: 0.2 }}
            >
              {error}
            </motion.p>
          )}
        </AnimatePresence>
      </div>
    );
  },
);
FloatingInput.displayName = "FloatingInput";

export { FloatingInput };
