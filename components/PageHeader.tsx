type PageHeaderProps = {
  title: string;
  description: string;
  color: string;
  links?: Array<{ href: string; label: string }>;
};

export function PageHeader({ title, description, color, links }: PageHeaderProps) {
  return (
    <header className="border-t-4 pt-6" style={{ borderTopColor: color }}>
      <h1 className="text-4xl font-extrabold tracking-tight text-ink">
        {title}
      </h1>
      <p className="mt-3 max-w-2xl text-lg text-ink-soft">{description}</p>
      {links && (
        <nav aria-label="Indikator di halaman ini" className="mt-6">
          <ul className="flex flex-wrap gap-x-6 gap-y-2 text-sm font-medium">
            {links.map((link) => (
              <li key={link.href}>
                <a
                  href={link.href}
                  className="text-ink-soft underline decoration-rule decoration-2 underline-offset-4 hover:text-ink hover:decoration-current"
                >
                  {link.label}
                </a>
              </li>
            ))}
          </ul>
        </nav>
      )}
    </header>
  );
}
