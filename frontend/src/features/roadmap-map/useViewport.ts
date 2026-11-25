/**
 * Zoom and pan of the map on pointer, wheel and keyboard (design note "Map zoom & pan"). The
 * maths is in `viewport.ts`; this hook only turns events into those calls. A pointer that moves
 * under 5 px is a click, so node buttons still click and focus; two pointers pinch; a quick
 * second tap on a node centres it.
 */
import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type FocusEvent,
  type KeyboardEvent,
  type MouseEvent,
  type PointerEvent,
} from "react";
import type { Point } from "./layout";
import {
  MAX_SCALE,
  MIN_SCALE,
  centerOn,
  clampPan,
  coverView,
  fit,
  fitWidth,
  panBy,
  panIntoView,
  zoomAround,
  type Size,
  type Viewport,
} from "./viewport";

const CLICK_SLOP = 5;
const DOUBLE_TAP_MS = 300;
const BUTTON_ZOOM = 1.25;
const KEY_PAN = 80;
const NODE_BOX = { halfWidth: 70, above: 78, below: 92 };

export interface ViewportOptions {
  content: Size;
  /** Changes when the drawing is replaced (another path, the phone layout): the view returns home. */
  resetKey: string;
  /** Phone: home is "fit to width"; else the start node at scale 1. */
  phone: boolean;
  /** Drawing coordinates of the "Start here" node centre. */
  start: Point | null;
  /** Called when a double tap centres a node, so a pending single tap can be dropped. */
  onDoubleTap?: () => void;
}

export interface ViewportControls {
  viewport: Viewport;
  /** True while a button or a jump moves the drawing, so it can glide. */
  smooth: boolean;
  canZoomIn: boolean;
  canZoomOut: boolean;
  zoomIn: () => void;
  zoomOut: () => void;
  fitAll: () => void;
  goToStart: () => void;
  centerOnPoint: (point: Point) => void;
  /** The view's own size, 0 until measured. */
  viewSize: Size;
  handlers: {
    onPointerDown: (event: PointerEvent<HTMLDivElement>) => void;
    onPointerMove: (event: PointerEvent<HTMLDivElement>) => void;
    onPointerUp: (event: PointerEvent<HTMLDivElement>) => void;
    onPointerCancel: (event: PointerEvent<HTMLDivElement>) => void;
    onClickCapture: (event: MouseEvent<HTMLDivElement>) => void;
    onKeyDown: (event: KeyboardEvent<HTMLDivElement>) => void;
    onFocus: (event: FocusEvent<HTMLDivElement>) => void;
  };
}

const IDLE: Viewport = { scale: 1, x: 0, y: 0 };

function distance(a: Point, b: Point): number {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

function middle(a: Point, b: Point): Point {
  return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
}

/** The node centre a pointer or focus target belongs to, in drawing coordinates. */
function nodeCentre(target: EventTarget | null): Point | null {
  if (!(target instanceof Element)) return null;
  const node = target.closest<HTMLElement>("[data-cx]");
  if (!node) return null;
  return { x: Number(node.dataset.cx), y: Number(node.dataset.cy) };
}

/** `attach` is the callback ref for the box that shows the map; `controls` is everything else. */
export function useViewport(options: ViewportOptions): {
  attach: (element: HTMLDivElement | null) => void;
  controls: ViewportControls;
} {
  const { content, resetKey, phone, start, onDoubleTap } = options;
  const [element, attach] = useState<HTMLDivElement | null>(null);
  const [viewSize, setViewSize] = useState<Size>({ width: 0, height: 0 });
  const [viewport, setViewportState] = useState<Viewport>(IDLE);
  const [smooth, setSmooth] = useState(false);
  const current = useRef<Viewport>(IDLE);
  const sizeRef = useRef<Size>(viewSize);
  const contentRef = useRef(content);
  useLayoutEffect(() => {
    contentRef.current = content;
  }, [content]);
  const placedFor = useRef<string | null>(null);

  const apply = useCallback((next: Viewport, glide: boolean) => {
    const clamped = clampPan(next, contentRef.current, sizeRef.current);
    current.current = clamped;
    setSmooth(glide);
    setViewportState(clamped);
  }, []);

  useLayoutEffect(() => {
    if (!element) return;
    const measure = () => {
      const size = { width: element.clientWidth, height: element.clientHeight };
      sizeRef.current = size;
      setViewSize(size);
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, [element]);

  const home = useCallback(
    (glide: boolean) => {
      if (phone) {
        apply(fitWidth(contentRef.current, sizeRef.current), glide);
        return;
      }
      const settled = start
        ? coverView(
            centerOn(start, sizeRef.current, 1),
            contentRef.current,
            sizeRef.current,
          )
        : fit(contentRef.current, sizeRef.current);
      apply(settled, glide);
    },
    [apply, phone, start],
  );

  useLayoutEffect(() => {
    if (viewSize.width === 0 || placedFor.current === resetKey) return;
    placedFor.current = resetKey;
    home(false);
  }, [home, resetKey, viewSize.width]);

  const centerOnPoint = useCallback(
    (point: Point) => {
      apply(centerOn(point, sizeRef.current, current.current.scale), true);
    },
    [apply],
  );

  const zoomBy = useCallback(
    (factor: number, point?: Point, glide = true) => {
      const size = sizeRef.current;
      const around = point ?? { x: size.width / 2, y: size.height / 2 };
      apply(zoomAround(current.current, factor, around), glide);
    },
    [apply],
  );

  useEffect(() => {
    if (!element) return;
    const onWheel = (event: WheelEvent) => {
      event.preventDefault();
      const unit = event.deltaMode === 1 ? 16 : 1;
      const speed = event.ctrlKey ? 0.01 : 0.0015;
      const box = element.getBoundingClientRect();
      zoomBy(
        Math.exp(-event.deltaY * unit * speed),
        { x: event.clientX - box.left, y: event.clientY - box.top },
        false,
      );
    };
    element.addEventListener("wheel", onWheel, { passive: false });
    return () => {
      element.removeEventListener("wheel", onWheel);
    };
  }, [element, zoomBy]);

  const pointers = useRef(new Map<number, Point>());
  const origin = useRef<Point | null>(null);
  const dragging = useRef(false);
  const swallowClick = useRef(false);
  const lastTap = useRef<{ at: number; point: Point } | null>(null);

  const local = (event: PointerEvent<HTMLDivElement>): Point => {
    const box = event.currentTarget.getBoundingClientRect();
    return { x: event.clientX - box.left, y: event.clientY - box.top };
  };

  const onPointerDown = (event: PointerEvent<HTMLDivElement>) => {
    if (event.pointerType === "mouse" && event.button !== 0) return;
    swallowClick.current = false;
    const at = local(event);
    pointers.current.set(event.pointerId, at);
    if (pointers.current.size === 1) {
      origin.current = at;
      dragging.current = false;
      return;
    }
    dragging.current = true;
    swallowClick.current = true;
    pointers.current.forEach((_, id) => {
      event.currentTarget.setPointerCapture(id);
    });
  };

  const onPointerMove = (event: PointerEvent<HTMLDivElement>) => {
    const before = pointers.current.get(event.pointerId);
    if (!before) return;
    const at = local(event);
    if (pointers.current.size === 2) {
      const others = [...pointers.current.entries()].filter(
        ([id]) => id !== event.pointerId,
      );
      const other = others[0]?.[1];
      if (!other) return;
      const oldDistance = distance(before, other);
      const oldMiddle = middle(before, other);
      pointers.current.set(event.pointerId, at);
      const newMiddle = middle(at, other);
      const factor = oldDistance === 0 ? 1 : distance(at, other) / oldDistance;
      const zoomed = zoomAround(current.current, factor, newMiddle);
      apply(
        panBy(zoomed, newMiddle.x - oldMiddle.x, newMiddle.y - oldMiddle.y),
        false,
      );
      return;
    }
    if (!dragging.current) {
      if (!origin.current || distance(at, origin.current) < CLICK_SLOP) return;
      dragging.current = true;
      swallowClick.current = true;
      event.currentTarget.setPointerCapture(event.pointerId);
    }
    pointers.current.set(event.pointerId, at);
    apply(panBy(current.current, at.x - before.x, at.y - before.y), false);
  };

  const endPointer = (event: PointerEvent<HTMLDivElement>) => {
    if (!pointers.current.has(event.pointerId)) return;
    const wasTap =
      event.type === "pointerup" &&
      !dragging.current &&
      pointers.current.size === 1;
    pointers.current.delete(event.pointerId);
    if (pointers.current.size === 0) dragging.current = false;
    if (!wasTap || event.pointerType !== "touch") return;
    const at = local(event);
    const previous = lastTap.current;
    lastTap.current = { at: event.timeStamp, point: at };
    const quick =
      previous !== null &&
      event.timeStamp - previous.at < DOUBLE_TAP_MS &&
      distance(previous.point, at) < 30;
    const centre = nodeCentre(event.target);
    if (!quick || !centre) return;
    lastTap.current = null;
    swallowClick.current = true;
    onDoubleTap?.();
    centerOnPoint(centre);
  };

  const onClickCapture = (event: MouseEvent<HTMLDivElement>) => {
    if (!swallowClick.current) return;
    swallowClick.current = false;
    event.preventDefault();
    event.stopPropagation();
  };

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.target !== event.currentTarget) return;
    const pan = (dx: number, dy: number) => {
      event.preventDefault();
      apply(panBy(current.current, dx, dy), true);
    };
    switch (event.key) {
      case "ArrowLeft":
        return pan(KEY_PAN, 0);
      case "ArrowRight":
        return pan(-KEY_PAN, 0);
      case "ArrowUp":
        return pan(0, KEY_PAN);
      case "ArrowDown":
        return pan(0, -KEY_PAN);
      case "+":
      case "=":
        event.preventDefault();
        return zoomBy(BUTTON_ZOOM);
      case "-":
      case "_":
        event.preventDefault();
        return zoomBy(1 / BUTTON_ZOOM);
      case "0":
        event.preventDefault();
        return fitAll();
    }
  };

  const onFocus = (event: FocusEvent<HTMLDivElement>) => {
    const centre = nodeCentre(event.target);
    if (!centre) return;
    apply(
      panIntoView(
        current.current,
        {
          x: centre.x - NODE_BOX.halfWidth,
          y: centre.y - NODE_BOX.above,
          width: NODE_BOX.halfWidth * 2,
          height: NODE_BOX.above + NODE_BOX.below,
        },
        sizeRef.current,
      ),
      true,
    );
  };

  const fitAll = () => {
    apply(
      phone
        ? fitWidth(contentRef.current, sizeRef.current)
        : fit(contentRef.current, sizeRef.current),
      true,
    );
  };

  const goToStart = () => {
    if (!start) return;
    apply(
      coverView(
        centerOn(start, sizeRef.current, 1),
        contentRef.current,
        sizeRef.current,
      ),
      true,
    );
  };

  const controls: ViewportControls = {
    viewport,
    smooth,
    viewSize,
    canZoomIn: viewport.scale < MAX_SCALE - 0.001,
    canZoomOut: viewport.scale > MIN_SCALE + 0.001,
    zoomIn: () => {
      zoomBy(BUTTON_ZOOM);
    },
    zoomOut: () => {
      zoomBy(1 / BUTTON_ZOOM);
    },
    fitAll,
    goToStart,
    centerOnPoint,
    handlers: {
      onPointerDown,
      onPointerMove,
      onPointerUp: endPointer,
      onPointerCancel: endPointer,
      onClickCapture,
      onKeyDown,
      onFocus,
    },
  };
  return { attach, controls };
}
