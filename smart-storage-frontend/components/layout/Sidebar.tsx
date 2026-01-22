"use client";
import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { clsx } from 'clsx';
import { 
  FolderOpen, 
  Settings, 
  LogOut, 
  LayoutDashboard,
  ShieldCheck 
} from 'lucide-react';
import { useAuthStore } from '@/store/authStore';

export const Sidebar = () => {
  const pathname = usePathname();
  const signOut = useAuthStore((state) => state.signOut);
  const user = useAuthStore((state) => state.user);

  const navigation = [
    { name: 'Projects', href: '/dashboard', icon: FolderOpen },
    { name: 'Settings', href: '/settings', icon: Settings },
  ];

  return (
    <div className="flex h-full w-64 flex-col border-r bg-white">
      {/* Header */}
      <div className="flex h-16 items-center border-b px-6">
        <LayoutDashboard className="mr-2 h-6 w-6 text-primary" />
        <span className="text-lg font-bold">Smart Storage</span>
      </div>

      {/* Nav Items */}
      <nav className="flex-1 space-y-1 px-3 py-4">
        {navigation.map((item) => {
          const isActive = pathname === item.href;
          return (
            <Link
              key={item.name}
              href={item.href}
              className={clsx(
                isActive 
                  ? "bg-gray-100 text-primary" 
                  : "text-gray-700 hover:bg-gray-50 hover:text-gray-900",
                "group flex items-center rounded-md px-3 py-2 text-sm font-medium"
              )}
            >
              <item.icon
                className={clsx(
                  isActive ? "text-primary" : "text-gray-400 group-hover:text-gray-500",
                  "mr-3 h-5 w-5 flex-shrink-0"
                )}
              />
              {item.name}
            </Link>
          );
        })}
      </nav>

      {/* User Footer */}
      <div className="border-t p-4">
        <div className="flex items-center">
          <div className="ml-3">
            <p className="text-sm font-medium text-gray-700">
              {user?.email || 'User'}
            </p>
            <button
              onClick={() => signOut()}
              className="mt-1 flex items-center text-xs text-red-500 hover:text-red-700"
            >
              <LogOut className="mr-1 h-3 w-3" />
              Sign out
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};