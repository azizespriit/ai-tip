import { z } from "zod";

export const profileUpdateSchema = z
  .object({
    full_name: z
      .string()
      .trim()
      .min(1, "Full name is required")
      .max(255, "Full name is too long"),
    current_password: z.string().optional(),
    new_password: z.string().optional(),
  })
  .superRefine((data, context) => {
    const currentPassword = data.current_password?.trim() ?? "";
    const newPassword = data.new_password?.trim() ?? "";

    const hasCurrentPassword = currentPassword.length > 0;
    const hasNewPassword = newPassword.length > 0;

    if (hasCurrentPassword !== hasNewPassword) {
      context.addIssue({
        code: z.ZodIssueCode.custom,
        path: hasCurrentPassword ? ["new_password"] : ["current_password"],
        message:
          "Both current password and new password are required to change password",
      });
      return;
    }

    if (!hasNewPassword) return;

    if (newPassword.length < 8) {
      context.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["new_password"],
        message: "New password must be at least 8 characters",
      });
    }

    if (!/[A-Z]/.test(newPassword)) {
      context.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["new_password"],
        message: "New password must contain an uppercase letter",
      });
    }

    if (!/[a-z]/.test(newPassword)) {
      context.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["new_password"],
        message: "New password must contain a lowercase letter",
      });
    }

    if (!/[0-9]/.test(newPassword)) {
      context.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["new_password"],
        message: "New password must contain a number",
      });
    }

    if (currentPassword === newPassword) {
      context.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["new_password"],
        message: "New password must be different from current password",
      });
    }
  });

export type ProfileUpdateFormValues = z.infer<typeof profileUpdateSchema>;

