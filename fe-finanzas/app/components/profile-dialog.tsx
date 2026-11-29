"use client";

import { useState, type FormEvent } from "react";
import type { AuthUser, PasswordChangePayload, ProfilePayload } from "../lib/api";
import { initialsFor } from "../lib/format";
import { Icon } from "./icons";
import { Modal } from "./modal";

const avatarColors = [
  "#c5e6b4",
  "#f3c99a",
  "#c5d7e6",
  "#d9c5e6",
  "#e6c5c5",
  "#c5e6de",
  "#e5dfb9",
  "#b9d8d1",
];

interface ProfileDialogProps {
  user: AuthUser;
  savingProfile: boolean;
  savingPassword: boolean;
  profileError: string | null;
  passwordError: string | null;
  onSaveProfile: (payload: ProfilePayload) => void;
  onChangePassword: (payload: PasswordChangePayload) => void;
  onLogout: () => void;
  onClose: () => void;
}

export function ProfileDialog({
  user,
  savingProfile,
  savingPassword,
  profileError,
  passwordError,
  onSaveProfile,
  onChangePassword,
  onLogout,
  onClose,
}: ProfileDialogProps) {
  const [fullName, setFullName] = useState(user.full_name);
  const [email, setEmail] = useState(user.email);
  const [avatarColor, setAvatarColor] = useState(user.avatar_color);

  function submitProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSaveProfile({
      full_name: fullName.trim(),
      email: email.trim(),
      avatar_color: avatarColor,
    });
  }

  function submitPassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    onChangePassword({
      current_password: String(data.get("current_password") ?? ""),
      new_password: String(data.get("new_password") ?? ""),
    });
  }

  return (
    <Modal title="Your profile" kicker="PERSONAL SETTINGS" onClose={onClose} className="profile-modal">
      <div className="profile-preview">
        <span className="profile-avatar-preview" style={{ background: avatarColor }}>
          {initialsFor(fullName || user.full_name)}
        </span>
        <div>
          <strong>{fullName || user.full_name}</strong>
          <span>{email || user.email}</span>
        </div>
      </div>

      <form onSubmit={submitProfile} className="dialog-form">
        <div className="form-row">
          <label className="form-label">
            Full name
            <input
              name="full_name"
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              required
              maxLength={120}
              autoFocus
            />
          </label>
          <label className="form-label">
            Email
            <input
              name="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              type="email"
              required
            />
          </label>
        </div>

        <div className="form-label">
          Avatar color
          <div className="avatar-color-picker">
            {avatarColors.map((color) => (
              <button
                key={color}
                type="button"
                className={`avatar-color ${avatarColor === color ? "selected" : ""}`}
                style={{ background: color }}
                aria-label={`Use ${color} as avatar color`}
                aria-pressed={avatarColor === color}
                onClick={() => setAvatarColor(color)}
              >
                {avatarColor === color && <Icon name="check" size={13} />}
              </button>
            ))}
          </div>
        </div>

        {profileError && (
          <p className="form-error">
            <Icon name="alert" size={15} />
            {profileError}
          </p>
        )}

        <div className="modal-actions">
          <button type="button" className="button button-light" onClick={onClose} disabled={savingProfile}>
            Cancel
          </button>
          <button type="submit" className="button button-dark" disabled={savingProfile}>
            <Icon name="check" size={16} />
            {savingProfile ? "Saving…" : "Save profile"}
          </button>
        </div>
      </form>

      <div className="profile-divider" />

      <form onSubmit={submitPassword} className="dialog-form">
        <div>
          <p className="section-kicker">SECURITY</p>
          <h3 className="profile-section-title">Change password</h3>
        </div>
        <div className="form-row">
          <label className="form-label">
            Current password
            <input name="current_password" type="password" autoComplete="current-password" required />
          </label>
          <label className="form-label">
            New password
            <input
              name="new_password"
              type="password"
              minLength={8}
              autoComplete="new-password"
              placeholder="At least 8 characters"
              required
            />
          </label>
        </div>
        {passwordError && (
          <p className="form-error">
            <Icon name="alert" size={15} />
            {passwordError}
          </p>
        )}
        <div className="modal-actions">
          <button type="submit" className="button button-light" disabled={savingPassword}>
            {savingPassword ? "Updating…" : "Update password"}
          </button>
        </div>
      </form>

      <div className="profile-divider" />
      <div className="profile-signout-row">
        <div>
          <strong>Sign out</strong>
          <span>End this session on this device.</span>
        </div>
        <button type="button" className="button button-danger" onClick={onLogout}>
          <Icon name="external" size={15} /> Sign out
        </button>
      </div>
    </Modal>
  );
}
