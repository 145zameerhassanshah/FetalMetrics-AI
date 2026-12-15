"use client";

import {
  useState,
  useEffect,
  useRef,
  useCallback,
} from "react";

import Link from "next/link";

import {
  ChevronDown,
  UserRound,
  LockKeyhole,
  LogOut,
} from "lucide-react";

import { useSession } from "@/features/auth/session-gate";
import { authService } from "@/features/auth/auth.service";

import {
  profileService,
  type ProfileUser,
} from "@/features/profile/profile.service";

import { toast } from "@/services/toast";

export function ProfileMenu() {
  const session = useSession();
  const container = useRef<HTMLDivElement>(null);

  const [profile, setProfile] =
    useState<ProfileUser | null>(null);

  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [photoError, setPhotoError] = useState(false);

  const refreshProfile = useCallback(async () => {
    try {
      const data = await profileService.getProfile();

      setProfile(data);
      setPhotoError(false);
    } catch (error) {
      console.error("Unable to load profile", error);
    }
  }, []);

  useEffect(() => {
    void refreshProfile();

    const handleUpdate = () => {
      void refreshProfile();
    };

    window.addEventListener(
      "fm-profile-updated",
      handleUpdate
    );

    return () => {
      window.removeEventListener(
        "fm-profile-updated",
        handleUpdate
      );
    };
  }, [refreshProfile]);

  useEffect(() => {
    function outsideClick(event: MouseEvent) {
      if (
        container.current &&
        !container.current.contains(event.target as Node)
      ) {
        setOpen(false);
      }
    }

    function escapeKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
      }
    }

    document.addEventListener(
      "mousedown",
      outsideClick
    );

    document.addEventListener(
      "keydown",
      escapeKey
    );

    return () => {
      document.removeEventListener(
        "mousedown",
        outsideClick
      );

      document.removeEventListener(
        "keydown",
        escapeKey
      );
    };
  }, []);

  const name =
    profile?.full_name ||
    session?.full_name ||
    "My Account";

  const email =
    profile?.email ||
    session?.email ||
    "";

  const role =
    (profile?.role || session?.role) === "admin"
      ? "Administrator"
      : profile?.role ||
        session?.role ||
        "Team Member";

  const photo = profile?.profile_photo;

  const initials = name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word[0])
    .join("")
    .toUpperCase();

  function avatar(large = false) {
    return (
      <span
        className={
          "fm-profile-avatar" +
          (large ? " fm-avatar-large" : "")
        }
      >
        {photo && !photoError ? (
          <img
            src={profileService.photoUrl(photo)}
            alt="Account photo"
            onError={() => setPhotoError(true)}
          />
        ) : (
          initials
        )}
      </span>
    );
  }

  async function signOut() {
    setBusy(true);

    try {
      await authService.logout();
      window.location.replace("/login");
    } catch {
      toast.error(
        "Sign out failed",
        "Please try again."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fm-profile" ref={container}>
      <button
        type="button"
        className="fm-profile-trigger"
        aria-label="Account menu"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        {avatar()}

        <span className="fm-profile-trigger-info">
          <strong>{name}</strong>
          <small>{role}</small>
        </span>

        <ChevronDown size={16} />
      </button>

      {open && (
        <div className="fm-profile-dropdown">
          <div className="fm-profile-summary">
            {avatar(true)}
            <strong>{name}</strong>
            <small>{email}</small>
          </div>

          <div className="fm-profile-divider" />

          <Link
            href="/dashboard/profile"
            className="fm-profile-item"
            onClick={() => setOpen(false)}
          >
            <UserRound size={18} />
            Edit Profile
          </Link>

          <Link
            href="/dashboard/profile#security"
            className="fm-profile-item"
            onClick={() => setOpen(false)}
          >
            <LockKeyhole size={18} />
            Change Password
          </Link>

          <div className="fm-profile-divider" />

          <button
            type="button"
            className="fm-profile-item fm-profile-danger"
            disabled={busy}
            onClick={() => void signOut()}
          >
            <LogOut size={18} />

            {busy
              ? "Signing out..."
              : "Sign Out"}
          </button>
        </div>
      )}
    </div>
  );
}
