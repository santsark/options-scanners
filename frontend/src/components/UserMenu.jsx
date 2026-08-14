import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { LogOut, User } from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { AUTH } from '@/constants/testIds/authFlow';

export default function UserMenu() {
  const { user, doLogout } = useAuth();
  if (!user) return null;
  const initials = (user.name || user.email || '?').split(' ').map((s) => s[0]).slice(0, 2).join('').toUpperCase();

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <button
          data-testid={AUTH.userMenuTrigger}
          className="flex items-center gap-2 rounded-md border border-zinc-800 bg-zinc-900 hover:bg-zinc-800 transition-colors duration-150 h-9 pl-1 pr-2.5"
        >
          {user.picture ? (
            <img src={user.picture} alt={user.name || user.email} className="w-7 h-7 rounded-sm object-cover" referrerPolicy="no-referrer" />
          ) : (
            <div className="w-7 h-7 rounded-sm bg-emerald-600 text-white text-[11px] font-bold flex items-center justify-center font-mono">{initials}</div>
          )}
          <span className="hidden sm:inline text-xs text-zinc-300 font-mono max-w-[10rem] truncate">
            {user.name || user.email}
          </span>
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="bg-zinc-950 border-zinc-800 text-zinc-100 w-56">
        <DropdownMenuLabel className="text-[10px] uppercase tracking-widest text-zinc-500 font-mono">Signed in as</DropdownMenuLabel>
        <div data-testid={AUTH.userMenuEmail} className="px-2 pb-2 text-xs text-zinc-300 truncate">{user.email}</div>
        <DropdownMenuSeparator className="bg-zinc-800" />
        <DropdownMenuItem className="text-xs" disabled>
          <User className="w-3.5 h-3.5 mr-2" />
          <span className="font-mono">ID: {user.user_id}</span>
        </DropdownMenuItem>
        <DropdownMenuSeparator className="bg-zinc-800" />
        <DropdownMenuItem
          data-testid={AUTH.logoutBtn}
          onClick={doLogout}
          className="text-xs text-red-400 focus:text-red-300 focus:bg-red-950/40 cursor-pointer"
        >
          <LogOut className="w-3.5 h-3.5 mr-2" />
          Sign out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
