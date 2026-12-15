"use client";

import Link from "next/link";

import {
  useEffect,
  useState,
  useCallback,
} from "react";

import { usePathname } from "next/navigation";

import {
  UserRound,
  ChevronRight,
} from "lucide-react";

import { useSession } from "@/features/auth/session-gate";

import {
  profileService,
  type ProfileUser,
} from "@/features/profile/profile.service";

type SidebarProfileProps = {
  onNavigate?: () => void;
};

export function SidebarProfile({
  onNavigate,
}: SidebarProfileProps) {
  const session = useSession();
  const pathname = usePathname();

  const [profile, setProfile] =
    useState<ProfileUser | null>(null);

  const [photoError, setPhotoError] =
    useState(false);

  const user = profile ?? session;

  const refreshProfile = useCallback(async () => {
    try {
      const data = await profileService.getProfile();

      setProfile(data);
      setPhotoError(false);

    } catch {
      // Keep existing session details as fallback.
    }
  }, []);

  useEffect(() => {
    void refreshProfile();

    function handleProfileUpdate() {
      void refreshProfile();
    }

    window.addEventListener(
      "fm-profile-updated",
      handleProfileUpdate,
    );

    return () => {
      window.removeEventListener(
        "fm-profile-updated",
        handleProfileUpdate,
      );
    };
  }, [refreshProfile]);

  const name = user?.full_name || "My Account";

  const role =
    user?.role === "admin"
      ? "Administrator"
      : profile?.professional_title ||
        user?.role ||
        "Team Member";

  const initials = name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word[0])
    .join("")
    .toUpperCase();

  const photo = profile?.profile_photo;

  const active =
    pathname === "/dashboard/profile";

  return (
    <section
      className="fm-sidebar-account"
      aria-label="Account"
    >

      <div className="fm-sidebar-account-info">

        <span className="fm-sidebar-avatar">
          {photo && !photoError ? (
            <img
              src={profileService.photoUrl(photo)}
              alt="Profile photo"
              onError={() => setPhotoError(true)}
            />
          ) : (
            initials || <UserRound size={22} />
          )}
        </span>

        <div className="fm-sidebar-user">
          <strong title={name}>
            {name}
          </strong>

          <small>{role}</small>
        </div>

      </div>

      <Link
        href="/dashboard/profile"
        className="fm-sidebar-profile-link"
        data-active={active}
        aria-current={active ? "page" : undefined}
        onClick={onNavigate}
      >
        <UserRound size={17} />

        <span>My Profile</span>

        <ChevronRight size={16} />
      </Link>

    </section>
  );
}
