// Eenvoudige lijn-iconen (inline SVG, geen externe bibliotheek).
type P = { size?: number };
const base = (size = 18) => ({
  width: size,
  height: size,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  "aria-hidden": true,
});

export const IconPlus = ({ size }: P) => (<svg {...base(size)}><path d="M12 5v14M5 12h14" /></svg>);
export const IconList = ({ size }: P) => (<svg {...base(size)}><path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01" /></svg>);
export const IconCheckSquare = ({ size }: P) => (<svg {...base(size)}><path d="M9 11l3 3L22 4" /><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" /></svg>);
export const IconFile = ({ size }: P) => (<svg {...base(size)}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><path d="M14 2v6h6" /></svg>);
export const IconFlask = ({ size }: P) => (<svg {...base(size)}><path d="M9 3h6M10 3v6L4.5 19a1.5 1.5 0 0 0 1.3 2h12.4a1.5 1.5 0 0 0 1.3-2L14 9V3" /><path d="M7 15h10" /></svg>);
export const IconGlobe = ({ size }: P) => (<svg {...base(size)}><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18" /></svg>);
export const IconActivity = ({ size }: P) => (<svg {...base(size)}><path d="M22 12h-4l-3 9L9 3l-3 9H2" /></svg>);
export const IconSearch = ({ size }: P) => (<svg {...base(size)}><circle cx="11" cy="11" r="7" /><path d="M21 21l-4.3-4.3" /></svg>);
export const IconX = ({ size }: P) => (<svg {...base(size)}><path d="M18 6L6 18M6 6l12 12" /></svg>);
export const IconCheck = ({ size }: P) => (<svg {...base(size)}><path d="M20 6L9 17l-5-5" /></svg>);
export const IconMinus = ({ size }: P) => (<svg {...base(size)}><path d="M5 12h14" /></svg>);
export const IconHelp = ({ size }: P) => (<svg {...base(size)}><circle cx="12" cy="12" r="9" /><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01" /></svg>);
export const IconLeft = ({ size }: P) => (<svg {...base(size)}><path d="M15 18l-6-6 6-6" /></svg>);
export const IconRight = ({ size }: P) => (<svg {...base(size)}><path d="M9 18l6-6-6-6" /></svg>);
export const IconDownload = ({ size }: P) => (<svg {...base(size)}><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><path d="M7 10l5 5 5-5" /><path d="M12 15V3" /></svg>);
export const IconRefresh = ({ size }: P) => (<svg {...base(size)}><path d="M21 12a9 9 0 1 1-2.6-6.4L21 8" /><path d="M21 3v5h-5" /></svg>);
export const IconStop = ({ size }: P) => (<svg {...base(size)}><rect x="6" y="6" width="12" height="12" rx="1" /></svg>);
export const IconAlert = ({ size }: P) => (<svg {...base(size)}><path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" /><path d="M12 9v4M12 17h.01" /></svg>);
export const IconExternal = ({ size }: P) => (<svg {...base(size)}><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" /><path d="M15 3h6v6M10 14L21 3" /></svg>);
export const IconTrash = ({ size }: P) => (<svg {...base(size)}><path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6" /></svg>);
