interface Props {
  children?: React.ReactNode;
}

export function Header({ children }: Props) {
  return (
    <header className="border-b border-ink/15">
      <div className="mx-auto flex h-14 w-full items-center justify-between gap-4 px-5 sm:px-8">
        <div className="flex items-baseline gap-1.5">
          <span className="font-serif text-[1.6rem] leading-none tracking-tight">Readme</span>
          <span className="rounded-[2px] bg-ink px-1 py-px font-mono text-[10px] font-medium leading-4 text-paper">AI</span>
        </div>
        <nav className="flex items-center gap-1">
          {children}
          <a
            href="https://github.com/Berkekrd/ReadmeAI"
            target="_blank"
            rel="noopener noreferrer"
            className="btn-text"
          >
            Source ↗
          </a>
        </nav>
      </div>
    </header>
  );
}
