import {
  MarkdownTextPrimitive,
  type CodeHeaderProps,
} from "@assistant-ui/react-markdown";
import { useState } from "react";
import remarkMath from "remark-math";
import katex from "rehype-katex";
import "katex/dist/katex.min.css";
import remarkGfm from "remark-gfm";
import highlight from "rehype-highlight";
import "highlight.js/styles/github-dark.css";
function CodeHeader({ language, code }: CodeHeaderProps) {
  const [label, change] = useState("Copy code");
  return (
    <div className="code-label">
      <span>{language || "Code"}</span>
      <button
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(code);
            change("Copied");
          } catch {
            change("Select text to copy");
          }
          setTimeout(() => change("Copy code"), 1800);
        }}
      >
        {label}
      </button>
    </div>
  );
}
export default function Markdown() {
  return (
    <MarkdownTextPrimitive
      defer={false}
      smooth={false}
      remarkPlugins={[remarkGfm, [remarkMath, { singleDollarTextMath: false }]]}
      className="prose prose-invert max-w-none"
      rehypePlugins={[
        [katex, { trust: false, maxExpand: 500, maxSize: 10 }],
        [highlight, { detect: false }],
      ]}
      components={{
        CodeHeader,
        img: ({ alt }) => <span>{alt}</span>,
        a: ({ href, children }) => (
          <a href={href} target="_blank" rel="noreferrer">
            {children}
          </a>
        ),
      }}
    />
  );
}
