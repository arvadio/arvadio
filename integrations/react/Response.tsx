import type { ComponentType, ReactNode } from "react";
export type ResponseNode = {
  id: string;
  type: string;
  props?: Record<string, unknown>;
  children?: ResponseNode[];
};
export type Surface = {
  message_id: string;
  index: number;
  spec: ResponseNode & { schema_version: string };
};
export type Renderers = Record<
  string,
  ComponentType<{ node: ResponseNode; children: ReactNode }>
>;
/** Only render code installed by the host. Unknown types fall back to the transcript. */
export function Response({
  item,
  renderers,
}: {
  item: Surface;
  renderers: Renderers;
}) {
  function draw(node: ResponseNode, depth: number): ReactNode {
    if (depth > 5 || !Object.hasOwn(renderers, node.type)) return null;
    const Renderer = renderers[node.type];
    return (
      <Renderer key={node.id} node={node}>
        {node.children?.map((child) => draw(child, depth + 1))}
      </Renderer>
    );
  }
  return item.spec.schema_version === "1.0" ? draw(item.spec, 0) : null;
}
