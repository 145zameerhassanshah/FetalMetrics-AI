"use client";

import {
  useState,
  useEffect,
  useRef,
  useCallback,
  type FormEvent,
} from "react";

import {
  Camera,
  UserRound,
  ShieldCheck,
  Save,
  LockKeyhole,
  Eye,
  EyeOff,
  LoaderCircle,
  AlertCircle,
  RefreshCw,
} from "lucide-react";

import { useRouter } from "next/navigation";

import {
  profileService,
  type ProfileUser,
} from "./profile.service";

import { toast } from "@/services/toast";

export function ProfileForm() {
  const router = useRouter();
  const photoInput = useRef<HTMLInputElement>(null);

  // Account information
  const [user, setUser] = useState<ProfileUser | null>(null);

  const [name, setName] = useState("");
  const [title, setTitle] = useState("");
  const [phone, setPhone] = useState("");

  // Password management
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [showPasswords, setShowPasswords] = useState(false);
  const [photoError, setPhotoError] = useState(false);

  // Application states
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState("");
  const [loadError, setLoadError] = useState("");

  // Centralized error handling
  function handleError(title: string, err: unknown) {
    const detail =
      err instanceof Error
        ? err.message
        : "Something went wrong. Please try again.";

    toast.error(title, detail);
  }

  // Synchronize profile information
  function syncProfile(data: ProfileUser) {
    setUser(data);

    window.dispatchEvent(
      new Event("fm-profile-updated")
    );
  }

  // Load account information
  const loadProfile = useCallback(async () => {
    setLoading(true);
    setLoadError("");

    try {
      const data = await profileService.getProfile();

      setUser(data);
      setName(data.full_name);
      setTitle(data.professional_title || "");
      setPhone(data.phone || "");
      setPhotoError(false);

    } catch (err) {
      const detail =
        err instanceof Error
          ? err.message
          : "Unable to retrieve account information.";

      setLoadError(detail);

    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadProfile();
  }, [loadProfile]);

  // Save personal information
  async function saveProfile(event: FormEvent) {
    event.preventDefault();

    if (busy) return;

    if (name.trim().length < 2) {
      toast.error(
        "Invalid name",
        "Please enter your full name."
      );
      return;
    }

    setBusy("profile");

    try {
      const updated = await profileService.updateProfile({
        full_name: name.trim(),
        professional_title: title.trim(),
        phone: phone.trim(),
      });

      syncProfile(updated);

      setName(updated.full_name);
      setTitle(updated.professional_title || "");
      setPhone(updated.phone || "");

      toast.success(
        "Profile updated",
        "Your changes have been saved successfully."
      );

    } catch (err) {
      handleError("Unable to update profile", err);

    } finally {
      setBusy("");
    }
  }

  // Upload profile picture
  async function uploadPhoto(file?: File) {
    if (!file || busy) return;

    if (!["image/jpeg", "image/png"].includes(file.type)) {
      toast.error(
        "Invalid image format",
        "Please select a JPG or PNG image."
      );
      return;
    }

    if (file.size === 0) {
      toast.error(
        "Invalid image",
        "The selected image is empty."
      );
      return;
    }

    if (file.size > 2 * 1024 * 1024) {
      toast.error(
        "Image too large",
        "Profile photo must be smaller than 2 MB."
      );
      return;
    }

    setBusy("photo");

    try {
      const updated =
        await profileService.uploadPhoto(file);

      setPhotoError(false);

      syncProfile(updated);

      toast.success(
        "Photo updated",
        "Your profile picture has been changed."
      );

    } catch (err) {
      handleError("Photo upload failed", err);

    } finally {
      setBusy("");
    }
  }

  // Reset personal information
  function resetProfile() {
    if (!user || busy) return;

    setName(user.full_name);
    setTitle(user.professional_title || "");
    setPhone(user.phone || "");

    toast.info(
      "Changes discarded",
      "Your saved profile details have been restored."
    );
  }

  // Change password
  async function savePassword(event: FormEvent) {
    event.preventDefault();

    if (busy) return;

    if (!currentPassword) {
      toast.error(
        "Current password required",
        "Please enter your current password."
      );
      return;
    }

    if (newPassword.length < 8) {
      toast.error(
        "Password too short",
        "Use at least 8 characters."
      );
      return;
    }

    if (newPassword.length > 256) {
      toast.error(
        "Password too long",
        "Use no more than 256 characters."
      );
      return;
    }

    if (newPassword !== confirmPassword) {
      toast.error(
        "Passwords do not match",
        "Please confirm your new password."
      );
      return;
    }

    if (currentPassword === newPassword) {
      toast.error(
        "Choose a different password",
        "Your new password must be different."
      );
      return;
    }

    setBusy("password");

    try {
      await profileService.changePassword(
        currentPassword,
        newPassword,
      );

      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");

      toast.success(
        "Password updated",
        "Please sign in using your new password."
      );

      router.replace("/login");

    } catch (err) {
      handleError("Password update failed", err);

    } finally {
      setBusy("");
    }
  }

  // Loading state
  if (loading) {
    return (
      <div
        className="fm-account-state"
        role="status"
        aria-live="polite"
      >
        <LoaderCircle
          className="fm-account-spinner"
          size={32}
        />

        <h3>Loading your profile</h3>

        <p>Retrieving your account information.</p>
      </div>
    );
  }

  // Account loading failure
  if (!user) {
    return (
      <div className="fm-account-state">
        <AlertCircle size={32} />

        <h3>Unable to load profile</h3>

        <p>{loadError}</p>

        <button
          type="button"
          className="fm-primary-button"
          onClick={() => void loadProfile()}
        >
          <RefreshCw size={16} />
          Try Again
        </button>
      </div>
    );
  }

  const initials = user.full_name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word[0])
    .join("")
    .toUpperCase();

  const role =
    user.role === "admin"
      ? "Administrator"
      : user.role;

  const profileChanged =
    name.trim() !== user.full_name ||
    title.trim() !== (user.professional_title || "") ||
    phone.trim() !== (user.phone || "");

  return (
    <div className="fm-account-page">

      {/* Page heading */}

      <header className="fm-account-heading">

        <span className="fm-account-breadcrumb">
          Dashboard / My Account
        </span>

        <h1>Account Settings</h1>

        <p>
          Manage your personal information,
          profile photo and account security.
        </p>

      </header>

      {/* Account layout */}

      <div className="fm-account-layout">

        {/* Profile summary */}

        <aside className="fm-account-card fm-account-summary">

          <div className="fm-account-avatar">

            {user.profile_photo && !photoError ? (
              <img
                src={profileService.photoUrl(
                  user.profile_photo
                )}
                alt="Your profile photo"
                onError={() => setPhotoError(true)}
              />
            ) : (
              <span>{initials || "U"}</span>
            )}

          </div>

          <h2>{user.full_name}</h2>

          <p>{user.professional_title || role}</p>

          <span className="fm-account-role">
            {role}
          </span>

          <input
            type="file"
            ref={photoInput}
            accept="image/jpeg,image/png"
            hidden
            onChange={(event) => {
              void uploadPhoto(event.target.files?.[0]);
              event.target.value = "";
            }}
          />

          <button
            type="button"
            className="fm-account-secondary"
            disabled={Boolean(busy)}
            onClick={() => photoInput.current?.click()}
          >
            {busy === "photo" ? (
              <LoaderCircle
                size={17}
                className="fm-account-spinner"
              />
            ) : (
              <Camera size={17} />
            )}

            {busy === "photo"
              ? "Uploading..."
              : "Change Photo"}

          </button>

          <small>
            JPG or PNG · Maximum 2 MB
          </small>

          <hr />

          <div className="fm-account-meta">
            <small>Organization</small>
            <strong>{user.organization_name}</strong>
          </div>

          <div className="fm-account-meta">
            <small>Email address</small>
            <strong>{user.email}</strong>
          </div>

        </aside>

        {/* Main profile settings */}

        <div className="fm-account-main">

          {/* Personal information */}

          <section className="fm-account-card">

            <div className="fm-account-section-header">

              <UserRound size={21} />

              <div>
                <h2>Personal Information</h2>
                <p>
                  Update your personal and professional details.
                </p>
              </div>

            </div>

            <form onSubmit={saveProfile} noValidate>

              <div className="fm-account-grid">

                <label>
                  Full name

                  <input
                    value={name}
                    required
                    minLength={2}
                    maxLength={100}
                    autoComplete="name"
                    disabled={Boolean(busy)}
                    onChange={(e) =>
                      setName(e.target.value)
                    }
                  />

                </label>

                <label>
                  Professional title

                  <input
                    value={title}
                    maxLength={100}
                    placeholder="e.g. AI Engineer"
                    disabled={Boolean(busy)}
                    onChange={(e) =>
                      setTitle(e.target.value)
                    }
                  />

                </label>

                <label>
                  Email address

                  <input
                    type="email"
                    value={user.email}
                    readOnly
                  />

                  <small>Used for account sign-in.</small>

                </label>

                <label>
                  Phone number

                  <input
                    type="tel"
                    value={phone}
                    maxLength={30}
                    autoComplete="tel"
                    placeholder="+92 300 1234567"
                    disabled={Boolean(busy)}
                    onChange={(e) =>
                      setPhone(e.target.value)
                    }
                  />

                </label>

                <label>
                  Organization

                  <input
                    value={user.organization_name}
                    readOnly
                  />

                </label>

                <label>
                  Account role

                  <input
                    value={role}
                    readOnly
                  />

                </label>

              </div>

              <div className="fm-account-actions">

                <button
                  type="button"
                  className="fm-account-secondary"
                  disabled={
                    Boolean(busy) || !profileChanged
                  }
                  onClick={resetProfile}
                >
                  Reset
                </button>

                <button
                  type="submit"
                  className="fm-primary-button"
                  disabled={
                    Boolean(busy) || !profileChanged
                  }
                >

                  {busy === "profile" ? (
                    <LoaderCircle
                      size={17}
                      className="fm-account-spinner"
                    />
                  ) : (
                    <Save size={17} />
                  )}

                  {busy === "profile"
                    ? "Saving..."
                    : "Save Changes"}

                </button>

              </div>

            </form>

          </section>

          {/* Password and security */}

          <section
            className="fm-account-card"
            id="security"
          >

            <div className="fm-account-section-header">

              <ShieldCheck size={23} />

              <div>
                <h2>Password & Security</h2>
                <p>Keep your account protected.</p>
              </div>

            </div>

            <form onSubmit={savePassword} noValidate>

              <div className="fm-account-password-fields">

                <label>
                  Current password

                  <input
                    required
                    type={
                      showPasswords ? "text" : "password"
                    }
                    autoComplete="current-password"
                    maxLength={256}
                    value={currentPassword}
                    disabled={Boolean(busy)}
                    onChange={(e) =>
                      setCurrentPassword(e.target.value)
                    }
                  />

                </label>

                <label>
                  New password

                  <input
                    required
                    type={
                      showPasswords ? "text" : "password"
                    }
                    autoComplete="new-password"
                    minLength={8}
                    maxLength={256}
                    value={newPassword}
                    disabled={Boolean(busy)}
                    onChange={(e) =>
                      setNewPassword(e.target.value)
                    }
                  />

                  <small>Minimum 8 characters.</small>

                </label>

                <label>
                  Confirm new password

                  <input
                    required
                    type={
                      showPasswords ? "text" : "password"
                    }
                    autoComplete="new-password"
                    maxLength={256}
                    value={confirmPassword}
                    disabled={Boolean(busy)}
                    onChange={(e) =>
                      setConfirmPassword(e.target.value)
                    }
                  />

                </label>

                <button
                  type="button"
                  className="fm-account-password-toggle"
                  aria-pressed={showPasswords}
                  onClick={() =>
                    setShowPasswords(!showPasswords)
                  }
                >

                  {showPasswords
                    ? <EyeOff size={17} />
                    : <Eye size={17} />}

                  {showPasswords
                    ? "Hide passwords"
                    : "Show passwords"}

                </button>

              </div>

              <div className="fm-account-security-note">

                <LockKeyhole size={18} />

                <p>
                  Use a strong, unique password.
                  After changing your password,
                  you will need to sign in again.
                </p>

              </div>

              <div className="fm-account-actions">

                <button
                  className="fm-primary-button"
                  type="submit"
                  disabled={Boolean(busy)}
                >

                  {busy === "password" ? (
                    <LoaderCircle
                      size={17}
                      className="fm-account-spinner"
                    />
                  ) : (
                    <LockKeyhole size={17} />
                  )}

                  {busy === "password"
                    ? "Updating..."
                    : "Update Password"}

                </button>

              </div>

            </form>

          </section>

        </div>

      </div>

    </div>
  );
}
