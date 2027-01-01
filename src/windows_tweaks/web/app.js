// node_modules/@lit/reactive-element/css-tag.js
var T = globalThis, I = T.ShadowRoot && (T.ShadyCSS === void 0 || T.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, D = /* @__PURE__ */ Symbol(), se = /* @__PURE__ */ new WeakMap(), M = class {
  constructor(e, t, i) {
    if (this._$cssResult$ = !0, i !== D) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = e, this.t = t;
  }
  get styleSheet() {
    let e = this.o, t = this.t;
    if (I && e === void 0) {
      let i = t !== void 0 && t.length === 1;
      i && (e = se.get(t)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), i && se.set(t, e));
    }
    return e;
  }
  toString() {
    return this.cssText;
  }
}, ie = (n) => new M(typeof n == "string" ? n : n + "", void 0, D), V = (n, ...e) => {
  let t = n.length === 1 ? n[0] : e.reduce((i, s, r) => i + ((o) => {
    if (o._$cssResult$ === !0) return o.cssText;
    if (typeof o == "number") return o;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + o + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(s) + n[r + 1], n[0]);
  return new M(t, n, D);
}, re = (n, e) => {
  if (I) n.adoptedStyleSheets = e.map((t) => t instanceof CSSStyleSheet ? t : t.styleSheet);
  else for (let t of e) {
    let i = document.createElement("style"), s = T.litNonce;
    s !== void 0 && i.setAttribute("nonce", s), i.textContent = t.cssText, n.appendChild(i);
  }
}, B = I ? (n) => n : (n) => n instanceof CSSStyleSheet ? ((e) => {
  let t = "";
  for (let i of e.cssRules) t += i.cssText;
  return ie(t);
})(n) : n;

// node_modules/@lit/reactive-element/reactive-element.js
var { is: ye, defineProperty: xe, getOwnPropertyDescriptor: _e, getOwnPropertyNames: we, getOwnPropertySymbols: ke, getPrototypeOf: Se } = Object, L = globalThis, ae = L.trustedTypes, Ae = ae ? ae.emptyScript : "", Ee = L.reactiveElementPolyfillSupport, R = (n, e) => n, W = { toAttribute(n, e) {
  switch (e) {
    case Boolean:
      n = n ? Ae : null;
      break;
    case Object:
    case Array:
      n = n == null ? n : JSON.stringify(n);
  }
  return n;
}, fromAttribute(n, e) {
  let t = n;
  switch (e) {
    case Boolean:
      t = n !== null;
      break;
    case Number:
      t = n === null ? null : Number(n);
      break;
    case Object:
    case Array:
      try {
        t = JSON.parse(n);
      } catch {
        t = null;
      }
  }
  return t;
} }, oe = (n, e) => !ye(n, e), ne = { attribute: !0, type: String, converter: W, reflect: !1, useDefault: !1, hasChanged: oe };
Symbol.metadata ??= /* @__PURE__ */ Symbol("metadata"), L.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var $ = class extends HTMLElement {
  static addInitializer(e) {
    this._$Ei(), (this.l ??= []).push(e);
  }
  static get observedAttributes() {
    return this.finalize(), this._$Eh && [...this._$Eh.keys()];
  }
  static createProperty(e, t = ne) {
    if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
      let i = /* @__PURE__ */ Symbol(), s = this.getPropertyDescriptor(e, i, t);
      s !== void 0 && xe(this.prototype, e, s);
    }
  }
  static getPropertyDescriptor(e, t, i) {
    let { get: s, set: r } = _e(this.prototype, e) ?? { get() {
      return this[t];
    }, set(o) {
      this[t] = o;
    } };
    return { get: s, set(o) {
      let h = s?.call(this);
      r?.call(this, o), this.requestUpdate(e, h, i);
    }, configurable: !0, enumerable: !0 };
  }
  static getPropertyOptions(e) {
    return this.elementProperties.get(e) ?? ne;
  }
  static _$Ei() {
    if (this.hasOwnProperty(R("elementProperties"))) return;
    let e = Se(this);
    e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
  }
  static finalize() {
    if (this.hasOwnProperty(R("finalized"))) return;
    if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(R("properties"))) {
      let t = this.properties, i = [...we(t), ...ke(t)];
      for (let s of i) this.createProperty(s, t[s]);
    }
    let e = this[Symbol.metadata];
    if (e !== null) {
      let t = litPropertyMetadata.get(e);
      if (t !== void 0) for (let [i, s] of t) this.elementProperties.set(i, s);
    }
    this._$Eh = /* @__PURE__ */ new Map();
    for (let [t, i] of this.elementProperties) {
      let s = this._$Eu(t, i);
      s !== void 0 && this._$Eh.set(s, t);
    }
    this.elementStyles = this.finalizeStyles(this.styles);
  }
  static finalizeStyles(e) {
    let t = [];
    if (Array.isArray(e)) {
      let i = new Set(e.flat(1 / 0).reverse());
      for (let s of i) t.unshift(B(s));
    } else e !== void 0 && t.push(B(e));
    return t;
  }
  static _$Eu(e, t) {
    let i = t.attribute;
    return i === !1 ? void 0 : typeof i == "string" ? i : typeof e == "string" ? e.toLowerCase() : void 0;
  }
  constructor() {
    super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
  }
  _$Ev() {
    this._$ES = new Promise((e) => this.enableUpdating = e), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((e) => e(this));
  }
  addController(e) {
    (this._$EO ??= /* @__PURE__ */ new Set()).add(e), this.renderRoot !== void 0 && this.isConnected && e.hostConnected?.();
  }
  removeController(e) {
    this._$EO?.delete(e);
  }
  _$E_() {
    let e = /* @__PURE__ */ new Map(), t = this.constructor.elementProperties;
    for (let i of t.keys()) this.hasOwnProperty(i) && (e.set(i, this[i]), delete this[i]);
    e.size > 0 && (this._$Ep = e);
  }
  createRenderRoot() {
    let e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
    return re(e, this.constructor.elementStyles), e;
  }
  connectedCallback() {
    this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
  }
  enableUpdating(e) {
  }
  disconnectedCallback() {
    this._$EO?.forEach((e) => e.hostDisconnected?.());
  }
  attributeChangedCallback(e, t, i) {
    this._$AK(e, i);
  }
  _$ET(e, t) {
    let i = this.constructor.elementProperties.get(e), s = this.constructor._$Eu(e, i);
    if (s !== void 0 && i.reflect === !0) {
      let r = (i.converter?.toAttribute !== void 0 ? i.converter : W).toAttribute(t, i.type);
      this._$Em = e, r == null ? this.removeAttribute(s) : this.setAttribute(s, r), this._$Em = null;
    }
  }
  _$AK(e, t) {
    let i = this.constructor, s = i._$Eh.get(e);
    if (s !== void 0 && this._$Em !== s) {
      let r = i.getPropertyOptions(s), o = typeof r.converter == "function" ? { fromAttribute: r.converter } : r.converter?.fromAttribute !== void 0 ? r.converter : W;
      this._$Em = s;
      let h = o.fromAttribute(t, r.type);
      this[s] = h ?? this._$Ej?.get(s) ?? h, this._$Em = null;
    }
  }
  requestUpdate(e, t, i, s = !1, r) {
    if (e !== void 0) {
      let o = this.constructor;
      if (s === !1 && (r = this[e]), i ??= o.getPropertyOptions(e), !((i.hasChanged ?? oe)(r, t) || i.useDefault && i.reflect && r === this._$Ej?.get(e) && !this.hasAttribute(o._$Eu(e, i)))) return;
      this.C(e, t, i);
    }
    this.isUpdatePending === !1 && (this._$ES = this._$EP());
  }
  C(e, t, { useDefault: i, reflect: s, wrapped: r }, o) {
    i && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, o ?? t ?? this[e]), r !== !0 || o !== void 0) || (this._$AL.has(e) || (this.hasUpdated || i || (t = void 0), this._$AL.set(e, t)), s === !0 && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
  }
  async _$EP() {
    this.isUpdatePending = !0;
    try {
      await this._$ES;
    } catch (t) {
      Promise.reject(t);
    }
    let e = this.scheduleUpdate();
    return e != null && await e, !this.isUpdatePending;
  }
  scheduleUpdate() {
    return this.performUpdate();
  }
  performUpdate() {
    if (!this.isUpdatePending) return;
    if (!this.hasUpdated) {
      if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
        for (let [s, r] of this._$Ep) this[s] = r;
        this._$Ep = void 0;
      }
      let i = this.constructor.elementProperties;
      if (i.size > 0) for (let [s, r] of i) {
        let { wrapped: o } = r, h = this[s];
        o !== !0 || this._$AL.has(s) || h === void 0 || this.C(s, void 0, r, h);
      }
    }
    let e = !1, t = this._$AL;
    try {
      e = this.shouldUpdate(t), e ? (this.willUpdate(t), this._$EO?.forEach((i) => i.hostUpdate?.()), this.update(t)) : this._$EM();
    } catch (i) {
      throw e = !1, this._$EM(), i;
    }
    e && this._$AE(t);
  }
  willUpdate(e) {
  }
  _$AE(e) {
    this._$EO?.forEach((t) => t.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(e)), this.updated(e);
  }
  _$EM() {
    this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
  }
  get updateComplete() {
    return this.getUpdateComplete();
  }
  getUpdateComplete() {
    return this._$ES;
  }
  shouldUpdate(e) {
    return !0;
  }
  update(e) {
    this._$Eq &&= this._$Eq.forEach((t) => this._$ET(t, this[t])), this._$EM();
  }
  updated(e) {
  }
  firstUpdated(e) {
  }
};
$.elementStyles = [], $.shadowRootOptions = { mode: "open" }, $[R("elementProperties")] = /* @__PURE__ */ new Map(), $[R("finalized")] = /* @__PURE__ */ new Map(), Ee?.({ ReactiveElement: $ }), (L.reactiveElementVersions ??= []).push("2.1.2");

// node_modules/lit-html/lit-html.js
var Z = globalThis, le = (n) => n, z = Z.trustedTypes, de = z ? z.createPolicy("lit-html", { createHTML: (n) => n }) : void 0, fe = "$lit$", y = `lit$${Math.random().toFixed(9).slice(2)}$`, be = "?" + y, Ce = `<${be}>`, k = document, P = () => k.createComment(""), U = (n) => n === null || typeof n != "object" && typeof n != "function", G = Array.isArray, Me = (n) => G(n) || typeof n?.[Symbol.iterator] == "function", q = `[ 	
\f\r]`, O = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, ce = /-->/g, pe = />/g, _ = RegExp(`>|${q}(?:([^\\s"'>=/]+)(${q}*=${q}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), he = /'/g, ue = /"/g, me = /^(?:script|style|textarea|title)$/i, X = (n) => (e, ...t) => ({ _$litType$: n, strings: e, values: t }), d = X(1), g = X(2), ze = X(3), S = /* @__PURE__ */ Symbol.for("lit-noChange"), b = /* @__PURE__ */ Symbol.for("lit-nothing"), ge = /* @__PURE__ */ new WeakMap(), w = k.createTreeWalker(k, 129);
function ve(n, e) {
  if (!G(n) || !n.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return de !== void 0 ? de.createHTML(e) : e;
}
var Re = (n, e) => {
  let t = n.length - 1, i = [], s, r = e === 2 ? "<svg>" : e === 3 ? "<math>" : "", o = O;
  for (let h = 0; h < t; h++) {
    let l = n[h], u, f, p = -1, m = 0;
    for (; m < l.length && (o.lastIndex = m, f = o.exec(l), f !== null); ) m = o.lastIndex, o === O ? f[1] === "!--" ? o = ce : f[1] !== void 0 ? o = pe : f[2] !== void 0 ? (me.test(f[2]) && (s = RegExp("</" + f[2], "g")), o = _) : f[3] !== void 0 && (o = _) : o === _ ? f[0] === ">" ? (o = s ?? O, p = -1) : f[1] === void 0 ? p = -2 : (p = o.lastIndex - f[2].length, u = f[1], o = f[3] === void 0 ? _ : f[3] === '"' ? ue : he) : o === ue || o === he ? o = _ : o === ce || o === pe ? o = O : (o = _, s = void 0);
    let a = o === _ && n[h + 1].startsWith("/>") ? " " : "";
    r += o === O ? l + Ce : p >= 0 ? (i.push(u), l.slice(0, p) + fe + l.slice(p) + y + a) : l + y + (p === -2 ? h : a);
  }
  return [ve(n, r + (n[t] || "<?>") + (e === 2 ? "</svg>" : e === 3 ? "</math>" : "")), i];
}, N = class n {
  constructor({ strings: e, _$litType$: t }, i) {
    let s;
    this.parts = [];
    let r = 0, o = 0, h = e.length - 1, l = this.parts, [u, f] = Re(e, t);
    if (this.el = n.createElement(u, i), w.currentNode = this.el.content, t === 2 || t === 3) {
      let p = this.el.content.firstChild;
      p.replaceWith(...p.childNodes);
    }
    for (; (s = w.nextNode()) !== null && l.length < h; ) {
      if (s.nodeType === 1) {
        if (s.hasAttributes()) for (let p of s.getAttributeNames()) if (p.endsWith(fe)) {
          let m = f[o++], a = s.getAttribute(p).split(y), c = /([.?@])?(.*)/.exec(m);
          l.push({ type: 1, index: r, name: c[2], strings: a, ctor: c[1] === "." ? K : c[1] === "?" ? F : c[1] === "@" ? Q : E }), s.removeAttribute(p);
        } else p.startsWith(y) && (l.push({ type: 6, index: r }), s.removeAttribute(p));
        if (me.test(s.tagName)) {
          let p = s.textContent.split(y), m = p.length - 1;
          if (m > 0) {
            s.textContent = z ? z.emptyScript : "";
            for (let a = 0; a < m; a++) s.append(p[a], P()), w.nextNode(), l.push({ type: 2, index: ++r });
            s.append(p[m], P());
          }
        }
      } else if (s.nodeType === 8) if (s.data === be) l.push({ type: 2, index: r });
      else {
        let p = -1;
        for (; (p = s.data.indexOf(y, p + 1)) !== -1; ) l.push({ type: 7, index: r }), p += y.length - 1;
      }
      r++;
    }
  }
  static createElement(e, t) {
    let i = k.createElement("template");
    return i.innerHTML = e, i;
  }
};
function A(n, e, t = n, i) {
  if (e === S) return e;
  let s = i !== void 0 ? t._$Co?.[i] : t._$Cl, r = U(e) ? void 0 : e._$litDirective$;
  return s?.constructor !== r && (s?._$AO?.(!1), r === void 0 ? s = void 0 : (s = new r(n), s._$AT(n, t, i)), i !== void 0 ? (t._$Co ??= [])[i] = s : t._$Cl = s), s !== void 0 && (e = A(n, s._$AS(n, e.values), s, i)), e;
}
var J = class {
  constructor(e, t) {
    this._$AV = [], this._$AN = void 0, this._$AD = e, this._$AM = t;
  }
  get parentNode() {
    return this._$AM.parentNode;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  u(e) {
    let { el: { content: t }, parts: i } = this._$AD, s = (e?.creationScope ?? k).importNode(t, !0);
    w.currentNode = s;
    let r = w.nextNode(), o = 0, h = 0, l = i[0];
    for (; l !== void 0; ) {
      if (o === l.index) {
        let u;
        l.type === 2 ? u = new H(r, r.nextSibling, this, e) : l.type === 1 ? u = new l.ctor(r, l.name, l.strings, this, e) : l.type === 6 && (u = new Y(r, this, e)), this._$AV.push(u), l = i[++h];
      }
      o !== l?.index && (r = w.nextNode(), o++);
    }
    return w.currentNode = k, s;
  }
  p(e) {
    let t = 0;
    for (let i of this._$AV) i !== void 0 && (i.strings !== void 0 ? (i._$AI(e, i, t), t += i.strings.length - 2) : i._$AI(e[t])), t++;
  }
}, H = class n {
  get _$AU() {
    return this._$AM?._$AU ?? this._$Cv;
  }
  constructor(e, t, i, s) {
    this.type = 2, this._$AH = b, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = i, this.options = s, this._$Cv = s?.isConnected ?? !0;
  }
  get parentNode() {
    let e = this._$AA.parentNode, t = this._$AM;
    return t !== void 0 && e?.nodeType === 11 && (e = t.parentNode), e;
  }
  get startNode() {
    return this._$AA;
  }
  get endNode() {
    return this._$AB;
  }
  _$AI(e, t = this) {
    e = A(this, e, t), U(e) ? e === b || e == null || e === "" ? (this._$AH !== b && this._$AR(), this._$AH = b) : e !== this._$AH && e !== S && this._(e) : e._$litType$ !== void 0 ? this.$(e) : e.nodeType !== void 0 ? this.T(e) : Me(e) ? this.k(e) : this._(e);
  }
  O(e) {
    return this._$AA.parentNode.insertBefore(e, this._$AB);
  }
  T(e) {
    this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
  }
  _(e) {
    this._$AH !== b && U(this._$AH) ? this._$AA.nextSibling.data = e : this.T(k.createTextNode(e)), this._$AH = e;
  }
  $(e) {
    let { values: t, _$litType$: i } = e, s = typeof i == "number" ? this._$AC(e) : (i.el === void 0 && (i.el = N.createElement(ve(i.h, i.h[0]), this.options)), i);
    if (this._$AH?._$AD === s) this._$AH.p(t);
    else {
      let r = new J(s, this), o = r.u(this.options);
      r.p(t), this.T(o), this._$AH = r;
    }
  }
  _$AC(e) {
    let t = ge.get(e.strings);
    return t === void 0 && ge.set(e.strings, t = new N(e)), t;
  }
  k(e) {
    G(this._$AH) || (this._$AH = [], this._$AR());
    let t = this._$AH, i, s = 0;
    for (let r of e) s === t.length ? t.push(i = new n(this.O(P()), this.O(P()), this, this.options)) : i = t[s], i._$AI(r), s++;
    s < t.length && (this._$AR(i && i._$AB.nextSibling, s), t.length = s);
  }
  _$AR(e = this._$AA.nextSibling, t) {
    for (this._$AP?.(!1, !0, t); e !== this._$AB; ) {
      let i = le(e).nextSibling;
      le(e).remove(), e = i;
    }
  }
  setConnected(e) {
    this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
  }
}, E = class {
  get tagName() {
    return this.element.tagName;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  constructor(e, t, i, s, r) {
    this.type = 1, this._$AH = b, this._$AN = void 0, this.element = e, this.name = t, this._$AM = s, this.options = r, i.length > 2 || i[0] !== "" || i[1] !== "" ? (this._$AH = Array(i.length - 1).fill(new String()), this.strings = i) : this._$AH = b;
  }
  _$AI(e, t = this, i, s) {
    let r = this.strings, o = !1;
    if (r === void 0) e = A(this, e, t, 0), o = !U(e) || e !== this._$AH && e !== S, o && (this._$AH = e);
    else {
      let h = e, l, u;
      for (e = r[0], l = 0; l < r.length - 1; l++) u = A(this, h[i + l], t, l), u === S && (u = this._$AH[l]), o ||= !U(u) || u !== this._$AH[l], u === b ? e = b : e !== b && (e += (u ?? "") + r[l + 1]), this._$AH[l] = u;
    }
    o && !s && this.j(e);
  }
  j(e) {
    e === b ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
  }
}, K = class extends E {
  constructor() {
    super(...arguments), this.type = 3;
  }
  j(e) {
    this.element[this.name] = e === b ? void 0 : e;
  }
}, F = class extends E {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(e) {
    this.element.toggleAttribute(this.name, !!e && e !== b);
  }
}, Q = class extends E {
  constructor(e, t, i, s, r) {
    super(e, t, i, s, r), this.type = 5;
  }
  _$AI(e, t = this) {
    if ((e = A(this, e, t, 0) ?? b) === S) return;
    let i = this._$AH, s = e === b && i !== b || e.capture !== i.capture || e.once !== i.once || e.passive !== i.passive, r = e !== b && (i === b || s);
    s && this.element.removeEventListener(this.name, this, i), r && this.element.addEventListener(this.name, this, e), this._$AH = e;
  }
  handleEvent(e) {
    typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
  }
}, Y = class {
  constructor(e, t, i) {
    this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = i;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  _$AI(e) {
    A(this, e);
  }
};
var Oe = Z.litHtmlPolyfillSupport;
Oe?.(N, H), (Z.litHtmlVersions ??= []).push("3.3.3");
var $e = (n, e, t) => {
  let i = t?.renderBefore ?? e, s = i._$litPart$;
  if (s === void 0) {
    let r = t?.renderBefore ?? null;
    i._$litPart$ = s = new H(e.insertBefore(P(), r), r, void 0, t ?? {});
  }
  return s._$AI(n), s;
};

// node_modules/lit-element/lit-element.js
var ee = globalThis, x = class extends $ {
  constructor() {
    super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
  }
  createRenderRoot() {
    let e = super.createRenderRoot();
    return this.renderOptions.renderBefore ??= e.firstChild, e;
  }
  update(e) {
    let t = this.render();
    this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = $e(t, this.renderRoot, this.renderOptions);
  }
  connectedCallback() {
    super.connectedCallback(), this._$Do?.setConnected(!0);
  }
  disconnectedCallback() {
    super.disconnectedCallback(), this._$Do?.setConnected(!1);
  }
  render() {
    return S;
  }
};
x._$litElement$ = !0, x.finalized = !0, ee.litElementHydrateSupport?.({ LitElement: x });
var Pe = ee.litElementPolyfillSupport;
Pe?.({ LitElement: x });
(ee.litElementVersions ??= []).push("4.2.2");

// src/app.js
var Ue = [
  { name: "Overview", icon: "home", group: "HOME" },
  { name: "Setup", icon: "sliders", group: "CONFIGURE" },
  { name: "Registry", icon: "registry", group: "REVIEW" },
  { name: "Apps", icon: "apps", group: "REVIEW" },
  { name: "Services", icon: "services", group: "REVIEW" },
  { name: "Startup", icon: "startup", group: "REVIEW" },
  { name: "Cleanup", icon: "cleanup", group: "REVIEW" },
  { name: "Registry backups", icon: "backup", group: "RECOVERY" },
  { name: "Audit log", icon: "audit", group: "RECOVERY" },
  { name: "About", icon: "about", group: "HELP" }
], Ne = {
  Overview: "Review saved choices, planned changes, and recovery options.",
  Setup: "Choose what to preserve, then review suggested changes.",
  Registry: "Review human-readable registry changes and their technical values.",
  Apps: "Decide which installed apps to keep, protect, or remove.",
  Services: "Inspect installed Windows services without changing them.",
  Startup: "Review startup entries and reversible startup changes.",
  Cleanup: "Review and run safe Windows-owned cleanup categories.",
  "Registry backups": "Restore, export, or import registry backups.",
  "Audit log": "Review commands executed and changes recorded locally.",
  About: "Learn about the desktop application and its safety model."
};
function C(n) {
  let e = {
    home: g`<path d="m3 11 9-7 9 7"/><path d="M6 10v10h12V10"/><path d="M10 20v-6h4v6"/>`,
    sliders: g`<path d="M6 3v18M12 3v18M18 3v18"/><circle cx="6" cy="8" r="2"/><circle cx="12" cy="15" r="2"/><circle cx="18" cy="7" r="2"/>`,
    registry: g`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M10 9v12M10 14h10"/>`,
    apps: g`<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>`,
    services: g`<circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3"/>`,
    startup: g`<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4Z"/>`,
    cleanup: g`<path d="m5 20 7-7"/><path d="m10 11 7-7 4 4-7 7Z"/><path d="m15 6 4 4"/>`,
    files: g`<path d="M4 7h6l2 2h8v11H4Z"/><path d="M4 7V4h7l2 3"/>`,
    windows: g`<rect x="3" y="4" width="18" height="15" rx="2"/><path d="M12 4v15M3 11h18"/><path d="M7 7h2M15 14h2"/>`,
    trash: g`<path d="M5 7h14M8 4h8l1 3M7 7l1 14h8l1-14"/><path d="M10 10v7M14 10v7"/>`,
    sync: g`<path d="M5 8a8 8 0 0 1 14-1"/><path d="m16 3 3 4-5 1M19 16A8 8 0 0 1 5 17"/><path d="m8 21-3-4 5-1"/>`,
    crash: g`<path d="M6 3h9l4 4v14H6Z"/><path d="M15 3v5h4M9 11l6 6M15 11l-6 6"/>`,
    check: g`<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 6-7"/>`,
    warning: g`<path d="m12 3 10 18H2Z"/><path d="M12 9v5M12 18h.01"/>`,
    error: g`<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>`,
    skipped: g`<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>`,
    backup: g`<path d="M4 8a8 8 0 1 1 1 9"/><path d="M4 4v5h5"/><path d="M12 8v5l3 2"/>`,
    audit: g`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m7 8 1 1 2-3M12 8h5M7 14l1 1 2-3M12 14h5M7 19h10"/>`,
    about: g`<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><circle cx="12" cy="7" r=".8" fill="currentColor"/>`
  };
  return g`<svg viewBox="0 0 24 24" aria-hidden="true">${e[n] || e.about}</svg>`;
}
var te = class extends x {
  static properties = {
    page: { type: String },
    data: { type: Object },
    loading: { type: Boolean },
    error: { type: String },
    selected: { type: Object },
    palette: { type: Object },
    status: { type: String },
    updateInfo: { type: Object }
  };
  static styles = V`
    :host {
      --bg: #f5f7fa;
      --surface: #fff;
      --surface-soft: #edf1f6;
      --surface-high: #e4e9f0;
      --text: #202124;
      --muted: #68707d;
      --primary: #0b57d0;
      --primary-hover: #0849af;
      --primary-soft: #dce8ff;
      --danger: #b3261e;
      display: block;
      color: var(--text);
      min-height: 100vh;
      background: var(--bg);
      font-family: Inter, "Segoe UI Variable", "Segoe UI", sans-serif;
      font-size: 14px;
      letter-spacing: .005em;
    }
    * { box-sizing: border-box; }
    button, input, select { font: inherit; }
    .shell {
      display: grid; grid-template-columns: 248px minmax(0, 1fr);
      height: 100vh; overflow: hidden;
    }
    aside {
      display: flex; flex-direction: column; padding: 22px 20px 18px;
      background: rgba(255, 255, 255, .96); border-right: 1px solid #e4e8ee;
      overflow-y: auto;
    }
    .brand-icon {
      display: block; width: 74px; height: 74px; object-fit: contain;
      margin: 0 auto 8px;
      filter: drop-shadow(0 3px 5px rgba(3, 60, 125, .12));
    }
    .brand {
      font-size: 15px; font-weight: 750; margin: 0 10px 6px;
      text-align: center;
    }
    .preview {
      align-self: center; margin: 0 10px 18px; padding: 5px 9px;
      color: var(--primary); background: var(--primary-soft); border-radius: 6px;
      font-size: 11px; font-weight: 700; letter-spacing: .05em;
    }
    .nav-group { margin: 8px 10px 4px; color: #78818e; font-size: 10px; letter-spacing: .08em; }
    nav button {
      width: 100%; display: flex; align-items: center; gap: 11px;
      border: 0; border-radius: 8px; padding: 9px 12px; margin: 2px 0;
      color: var(--text); background: transparent; cursor: pointer; text-align: left;
      transition: background .16s ease, color .16s ease, box-shadow .16s ease, transform .16s ease;
    }
    nav button:hover {
      background: var(--surface-high);
      box-shadow: 0 2px 7px rgba(27, 39, 57, .08);
      transform: translateY(-1px);
    }
    nav button.active { color: var(--primary); background: var(--primary-soft); }
    nav svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
    main {
      min-width: 0; min-height: 0; height: 100vh; overflow: hidden;
      padding: 32px 32px 24px; display: flex; flex-direction: column;
    }
    header { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; }
    h1 { margin: 0; font-size: 28px; letter-spacing: -.025em; }
    .description, .lede { color: var(--muted); line-height: 1.55; }
    .description { margin-top: 6px; }
    .status {
      margin: 22px 0 0; padding: 12px 15px; border-radius: 8px;
      background: var(--surface-soft); min-height: 44px; display: flex; align-items: center;
    }
    .status.error { color: var(--danger); background: #fce8e6; }
    .section { margin-top: 28px; min-height: 0; flex: 1; overflow: auto; }
    .section h2 { margin: 0 0 8px; font-size: 18px; }
    .lede { margin: 0 0 20px; }
    .toolbar { display: flex; gap: 8px; align-items: center; margin-bottom: 14px; }
    .spacer { flex: 1; }
    button.action {
      min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px;
      padding: 8px 14px; font-weight: 600; cursor: pointer;
      color: #344054; background: var(--surface);
      box-shadow: 0 1px 2px rgba(27, 39, 57, .05);
      transition:
        box-shadow .16s ease, transform .16s ease, background .16s ease,
        border-color .16s ease, color .16s ease;
    }
    button.action.primary {
      color: #fff; background: var(--primary); border-color: var(--primary);
      box-shadow: 0 2px 5px rgba(11, 87, 208, .2);
    }
    button.action:hover:not(:disabled) {
      color: var(--text); border-color: #aeb9c8; background: #f8faff;
      transform: translateY(-1px); box-shadow: 0 5px 13px rgba(27, 39, 57, .12);
    }
    button.action.primary:hover:not(:disabled) {
      color: #fff; background: var(--primary-hover); border-color: var(--primary-hover);
      box-shadow: 0 6px 16px rgba(11, 87, 208, .24);
    }
    button.action:active:not(:disabled) {
      transform: translateY(0); box-shadow: 0 2px 4px rgba(27, 39, 57, .1);
    }
    button.action:focus-visible {
      outline: 3px solid rgba(11, 87, 208, .24);
      outline-offset: 2px;
    }
    button.action:disabled {
      color: #929aa7; background: #e9edf3; border-color: #e1e6ed;
      cursor: default; box-shadow: none; transform: none;
    }
    .overview-grid, .cleanup-grid, .app-grid { display: grid; gap: 16px; }
    .overview-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .cleanup-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .app-grid { grid-template-columns: 1fr; }
    .card {
      background: var(--surface); border-radius: 12px; padding: 20px;
      box-shadow: 0 1px 0 rgba(24, 34, 48, .05);
      transition: box-shadow .18s ease, transform .18s ease;
    }
    .card:hover { box-shadow: 0 7px 20px rgba(24, 34, 48, .08); transform: translateY(-1px); }
    .card h3 { margin: 0 0 7px; font-size: 15px; }
    .card p { margin: 0; color: var(--muted); line-height: 1.5; }
    .card button { margin-top: 16px; }
    .cleanup-card { padding: 15px; display: flex; flex-direction: column; min-height: 190px; }
    .cleanup-card {
      position: relative; height: 190px; min-height: 190px; overflow: visible;
    }
    .cleanup-card.unavailable { background: var(--surface-soft); color: var(--muted); box-shadow: none; }
    .cleanup-card .icon { width: 28px; height: 28px; color: var(--primary); margin-bottom: 9px; }
    .cleanup-card .icon svg { width: 28px; height: 28px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
    .cleanup-card.unavailable .icon { color: var(--muted); }
    .cleanup-card .details { margin-top: 9px; color: var(--muted); font-size: 12px; }
    .cleanup-card h3 { min-height: 36px; line-height: 1.3; }
    .cleanup-card button { margin-top: auto; align-self: flex-end; }
    .cleanup-info {
      position: absolute; top: 13px; right: 13px; width: 20px; height: 20px;
      display: grid; place-items: center; border-radius: 50%; border: 1px solid #cfd7e3;
      color: var(--muted); background: var(--surface); font-size: 11px; font-weight: 700;
      cursor: help;
    }
    .cleanup-info .tooltip {
      position: absolute; right: 0; bottom: calc(100% + 8px); z-index: 4;
      width: 210px; padding: 9px 10px; border-radius: 8px;
      color: #fff; background: #243247; box-shadow: 0 8px 22px rgba(24, 34, 48, .2);
      font-size: 11px; font-weight: 450; line-height: 1.45;
      opacity: 0; transform: translateY(4px); pointer-events: none;
      transition: opacity .14s ease, transform .14s ease;
    }
    .cleanup-info:hover .tooltip, .cleanup-info:focus-visible .tooltip {
      opacity: 1; transform: translateY(0);
    }
    .service-controls { display: flex; align-items: center; gap: 8px; margin-bottom: 14px; }
    .service-controls input, .service-controls select {
      min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px;
      padding: 7px 10px; color: var(--text); background: var(--surface);
    }
    .service-controls input { min-width: 260px; }
    .registry-table { table-layout: fixed; }
    .registry-table th:nth-child(1), .registry-table td:nth-child(1) { width: 56px; text-align: center; }
    .registry-table th:nth-child(2), .registry-table td:nth-child(2) { width: 21%; }
    .registry-table th:nth-child(3), .registry-table td:nth-child(3) { width: 17%; }
    .registry-table th:nth-child(4), .registry-table td:nth-child(4) { width: 17%; }
    .registry-table th:nth-child(5), .registry-table td:nth-child(5) { width: 28%; }
    .registry-table th:nth-child(6), .registry-table td:nth-child(6) { width: 72px; text-align: center; }
    .registry-table td, .registry-table th {
      overflow: hidden; text-overflow: ellipsis;
    }
    .registry-table select { display: block; max-width: 180px; margin-top: 6px; }
    .state-mark {
      width: 22px; height: 22px; display: inline-flex; align-items: center;
      justify-content: center; color: var(--muted); border-radius: 50%;
    }
    .state-mark svg {
      width: 19px; height: 19px; fill: none; stroke: currentColor;
      stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round;
    }
    .state-mark.good { color: #137333; background: #e9f7ef; }
    .state-mark.attention { color: #9a6700; background: #fff4ce; }
    .state-mark.failed { color: var(--danger); background: #fce8e6; }
    .loader {
      display: flex; align-items: center; gap: 10px; color: var(--muted);
      min-height: 120px;
    }
    .loader::before {
      content: ""; width: 20px; height: 20px; border-radius: 50%;
      border: 2px solid #d7e0eb; border-top-color: var(--primary);
      animation: spin .8s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    .update-button {
      color: #6b4f00; background: #fef3d0; border-color: #efd99b;
    }
    table { width: 100%; border-collapse: separate; border-spacing: 0; overflow: hidden; border-radius: 10px; background: var(--surface); }
    th { padding: 10px 12px; text-align: left; color: var(--muted); background: var(--surface-soft); font-size: 12px; font-weight: 650; }
    td { padding: 10px 12px; border-top: 1px solid #edf0f4; vertical-align: top; font-size: 13px; }
    tbody tr:hover { background: #f8faff; }
    tbody tr.selected { background: #eef4ff; }
    input[type="checkbox"], select { accent-color: var(--primary); }
    select {
      max-width: 180px; border: 1px solid #d8dee8; border-radius: 6px;
      padding: 6px 8px; color: var(--text); background: var(--surface);
    }
    .muted { color: var(--muted); }
    .chip { display: inline-block; border-radius: 999px; padding: 3px 8px; background: var(--surface-soft); color: var(--muted); font-size: 11px; font-weight: 650; }
    .setup-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    label.preference { display: flex; align-items: center; gap: 10px; padding: 14px; border-radius: 10px; background: var(--surface-soft); }
    label.preference span { flex: 1; }
    label.preference input { accent-color: var(--primary); width: 18px; height: 18px; }
    .palette-layer { position: fixed; inset: 0; z-index: 20; display: flex; justify-content: center; align-items: flex-start; padding-top: 64px; background: rgba(32, 33, 36, .04); }
    .palette {
      width: min(760px, calc(100vw - 80px)); max-height: calc(100vh - 130px);
      display: flex; flex-direction: column; padding: 20px; background: var(--surface);
      border-radius: 14px; box-shadow: 0 22px 65px rgba(24, 34, 48, .25), 0 3px 12px rgba(24, 34, 48, .12);
    }
    .palette header { align-items: center; }
    .palette h2 { margin: 0; font-size: 17px; }
    .palette-content { margin: 14px 0; max-height: 45vh; overflow: auto; color: var(--muted); white-space: pre-wrap; line-height: 1.55; font-family: "Cascadia Code", Consolas, monospace; font-size: 12px; }
    .palette .actions { display: flex; gap: 8px; justify-content: flex-end; }
    kbd { color: var(--muted); background: var(--surface-soft); border-radius: 4px; padding: 3px 6px; font-size: 11px; }
    @media (max-width: 1050px) {
      .cleanup-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    }
    @media (max-width: 820px) {
      .shell { grid-template-columns: 210px minmax(0, 1fr); }
      main { padding: 24px 20px; }
      .cleanup-grid, .overview-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
  `;
  constructor() {
    super(), this.page = "Overview", this.data = null, this.loading = !0, this.error = "", this.status = "", this.selected = /* @__PURE__ */ new Set(), this.bulkOption = "", this.serviceQuery = "", this.serviceState = "", this.registryQuery = "", this.registryStatus = "", this.updateInfo = null, this.palette = null, this.handleKey = (e) => {
      this.palette && (e.key === "Escape" && this.cancelPalette(), e.key === "Enter" && this.confirmPalette());
    };
  }
  connectedCallback() {
    super.connectedCallback(), window.addEventListener("keydown", this.handleKey), window.pywebview?.api ? this.load(this.page) : window.addEventListener("pywebviewready", () => this.load(this.page), { once: !0 }), window.pywebview?.api ? this.checkForUpdates() : window.addEventListener("pywebviewready", () => this.checkForUpdates(), { once: !0 });
  }
  disconnectedCallback() {
    window.removeEventListener("keydown", this.handleKey), super.disconnectedCallback();
  }
  async load(e) {
    this.page = e, this.loading = !0, this.error = "", this.status = `Loading ${e}...`, this.selected = /* @__PURE__ */ new Set(), this.bulkOption = "";
    try {
      this.data = await window.pywebview.api.load_page(e), this.status = `Loaded ${e}.`;
    } catch (t) {
      this.error = String(t), this.status = `${e} failed.`;
    } finally {
      this.loading = !1;
    }
  }
  async perform(e, t = {}) {
    let i = new Set(this.selected), s = e === "registry_selection" || e === "set_registry_values";
    try {
      this.loading = !0, this.error = "";
      let r = await window.pywebview.api.perform(e, t);
      return this.status = r.message || "Operation complete.", await this.load(this.page), s && (this.selected = i), r;
    } catch (r) {
      return this.error = String(r), this.status = "Operation failed.", null;
    } finally {
      this.loading = !1;
    }
  }
  async checkForUpdates() {
    try {
      let e = await window.pywebview.api.update_notice();
      this.updateInfo = e?.revisions_differ ? e : null;
    } catch {
      this.updateInfo = null;
    }
  }
  openPalette(e, t, i = null, s = {}) {
    this.palette = { title: e, text: t, action: i, payload: s };
  }
  cancelPalette() {
    this.palette = null;
  }
  async confirmPalette() {
    if (!this.palette) return;
    let { action: e, payload: t } = this.palette;
    this.palette = null, e && await this.perform(e, t);
  }
  renderNavigation() {
    let e = "";
    return d`<nav>${Ue.map((t) => {
      let i = t.group !== e ? d`<div class="nav-group">${t.group}</div>` : "";
      return e = t.group, d`
        ${i}
        <button
          class=${this.page === t.name ? "active" : ""}
          aria-current=${this.page === t.name ? "page" : "false"}
          @click=${() => this.load(t.name)}
        >${C(t.icon)}<span>${t.name}</span></button>
      `;
    })}</nav>`;
  }
  renderOverview() {
    let e = [
      ["Setup", this.data?.setup_saved ? "Choices saved" : "Setup required", "Protect the features you use and choose optional app removals."],
      ["Registry", `${this.data?.selected_tweaks || 0} tweaks selected`, "Compare current values with configured changes."],
      ["Apps", `${this.data?.selected_apps || 0} apps selected`, "Keep, protect, or mark removable apps for review."],
      ["Registry backups", `${this.data?.backups || 0} complete`, "Inspect recovery points and restore when needed."]
    ];
    return d`<div class="overview-grid">${e.map(([t, i, s]) => d`
      <article class="card"><h3>${t}</h3><p class="muted">${i}</p><p>${s}</p>
        <button class="action" @click=${() => this.load(t)}>Open</button>
      </article>
    `)}</div>`;
  }
  renderSetup() {
    let e = this.data?.preferences || {};
    return d`
      <div class="setup-list">
        ${Object.entries(e).map(([t, i]) => d`
          <label class="preference"><span>${t.replaceAll("_", " ")}</span>
            <input type="checkbox" ?checked=${i}
              @change=${(s) => {
      this.data.preferences[t] = s.target.checked, this.requestUpdate();
    }}>
          </label>
        `)}
      </div>
      <div class="toolbar"><span class="spacer"></span><button class="action" @click=${() => this.load("Setup")}>Reload</button>
        <button class="action primary" @click=${() => this.perform("save_setup", {
      preferences: this.data.preferences,
      selected_tweaks: this.data.selected_tweaks || [],
      selected_apps: this.data.selected_apps || []
    })}>Save choices</button>
      </div>`;
  }
  renderRegistry() {
    let e = this.data?.results || [], t = e.flatMap(
      (a) => (a.values || []).map((c) => ({
        key: `${a.id}\0${c.name}`,
        item: a,
        value: c
      }))
    ), i = this.registryQuery.trim().toLowerCase(), s = t.filter((a) => {
      let c = `${a.item.description || ""} ${a.item.id} ${a.value.name || ""}`.toLowerCase();
      return (!i || c.includes(i)) && (!this.registryStatus || a.value.status === this.registryStatus);
    }), r = s.filter(
      (a) => !(a.item.protected_by || []).length
    ), o = t.filter((a) => this.selected.has(a.key)), h = o.length ? (o[0].value.options || []).filter(
      (a) => o.every(
        (c) => (c.value.options || []).some(
          (v) => JSON.stringify(v.value) === JSON.stringify(a.value)
        )
      )
    ) : [], l = [...new Set(o.map((a) => a.item.id))], u = (a, c) => {
      let v = new Set(this.selected);
      for (let j of t)
        j.item.id === a.id && (c ? v.add(j.key) : v.delete(j.key));
      this.selected = v, this.bulkOption = "", this.perform("registry_selection", { ids: [a.id], selected: c });
    }, f = (a) => {
      let c = new Set(this.selected);
      for (let v of r)
        a ? c.add(v.key) : c.delete(v.key);
      this.selected = c, this.bulkOption = "", this.perform("registry_selection", {
        ids: [...new Set(r.map((v) => v.item.id))],
        selected: a
      });
    }, p = (a, c) => {
      this.perform("set_registry_values", {
        values: [{
          tweak_id: a.item.id,
          name: a.value.name,
          value: c
        }]
      });
    }, m = (a) => a === "already_set" ? d`<span class="state-mark good" title=${a} aria-label=${a}>${C("check")}</span>` : a === "failed" ? d`<span class="state-mark failed" title=${a} aria-label=${a}>${C("error")}</span>` : a === "differs" || a === "pending" ? d`<span class="state-mark attention" title=${a} aria-label=${a}>${C("warning")}</span>` : d`<span class="state-mark" title=${a} aria-label=${a}>${C("skipped")}</span>`;
    return d`
      <div class="toolbar">
        <button class="action" @click=${() => this.load("Registry")}>Refresh</button>
        <input
          type="search"
          placeholder="Filter tweaks or values"
          value=${this.registryQuery}
          @input=${(a) => {
      this.registryQuery = a.target.value, this.requestUpdate();
    }}
          style="min-width: 220px; min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px; padding: 7px 10px;"
        >
        <select @change=${(a) => {
      this.registryStatus = a.target.value, this.requestUpdate();
    }}>
          <option value="">All states</option>
          <option value="differs">Differs</option>
          <option value="already_set">Already set</option>
          <option value="pending">Pending</option>
          <option value="failed">Failed</option>
        </select>
        ${o.length ? d`
          <span class="muted">${l.length} tweak${l.length === 1 ? "" : "s"} selected</span>
          <select ?disabled=${!h.length}
            @change=${(a) => {
      this.bulkOption = a.target.value, this.requestUpdate();
    }}>
            <option value="">Choose common option</option>
            ${h.map((a) => d`
              <option value=${JSON.stringify(a.value)}>${a.label}</option>
            `)}
          </select>
          <button class="action" ?disabled=${!this.bulkOption} @click=${() => this.perform(
      "set_registry_values",
      {
        values: o.map((a) => ({
          tweak_id: a.item.id,
          name: a.value.name,
          value: JSON.parse(this.bulkOption)
        }))
      }
    )}>Apply option</button>
        ` : ""}
        <span class="spacer"></span>
        <button class="action primary" ?disabled=${!l.length} @click=${() => this.openPalette(
      "Apply selected registry changes",
      e.filter((a) => l.includes(a.id)).map((a) => `${a.id}: ${a.status}`).join(`
`),
      "apply_registry",
      { ids: l }
    )}>Review selected</button>
      </div>
      <table class="registry-table"><thead><tr>
        <th><input type="checkbox"
          .checked=${r.length > 0 && r.every((a) => this.selected.has(a.key))}
          aria-label="Apply all registry tweaks"
          @change=${(a) => f(a.target.checked)}> Apply</th>
        <th>Tweak</th><th>Value</th><th>Current</th><th>Suggested</th><th>State</th>
      </tr></thead>
        <tbody>${s.map((a) => d`
          <tr class=${this.selected.has(a.key) ? "selected" : ""}>
            <td><input type="checkbox" .checked=${this.selected.has(a.key)}
              ?disabled=${!!(a.item.protected_by || []).length}
              title=${(a.item.protected_by || []).length ? `Protected by: ${a.item.protected_by.join(", ")}` : ""}
              aria-label=${`Include ${a.item.id} in apply plan`}
              @change=${(c) => u(a.item, c.target.checked)}></td>
            <td>${a.item.description || a.item.id}</td><td>${a.value.name || "(Default)"}</td>
            <td>${JSON.stringify(a.value.current)}</td>
            <td>
              ${JSON.stringify(a.value.desired)}
              ${a.value.options?.length ? d`
              <select @change=${(c) => p(a, JSON.parse(c.target.value))}>
                ${a.value.options.map((c) => d`
                  <option value=${JSON.stringify(c.value)}
                    ?selected=${JSON.stringify(c.value) === JSON.stringify(a.value.desired)}>
                    ${c.label}
                  </option>
                `)}
              </select>
              ` : ""}
            </td>
            <td>${m(a.value.status)}</td></tr>
        `)}</tbody>
      </table>`;
  }
  renderApps() {
    return d`<div class="app-grid">${(this.data?.packages || []).map((e) => d`
      <article class="card"><h3>${e.manifest_display_name || e.name}</h3>
        <p>${e.manifest_description || e.description || e.name}</p>
        <span class="chip">${e.classification}</span>
        <div class="toolbar"><span class="spacer"></span>
          <button class="action" @click=${() => this.perform("app_decision", { names: [e.name], decision: "deselect" })}>Keep</button>
          <button class="action" @click=${() => this.perform("app_decision", { names: [e.name], decision: "select" })}>Mark for removal</button>
          <button class="action" @click=${() => this.perform("app_decision", { names: [e.name], decision: "protect" })}>Always keep</button>
        </div>
      </article>
    `)}</div>`;
  }
  renderServices() {
    let e = this.data?.items || [], t = this.serviceQuery.trim().toLowerCase(), i = e.filter((s) => {
      let r = `${s.display_name || ""} ${s.name || ""} ${s.description || ""}`.toLowerCase();
      return (!t || r.includes(t)) && (!this.serviceState || s.state?.toLowerCase() === this.serviceState);
    });
    return d`
      <div class="service-controls">
        <input type="search" placeholder="Search services" value=${this.serviceQuery}
          @input=${(s) => {
      this.serviceQuery = s.target.value, this.requestUpdate();
    }}>
        <select @change=${(s) => {
      this.serviceState = s.target.value, this.requestUpdate();
    }}>
          <option value="">All states</option>
          <option value="running">Running</option>
          <option value="stopped">Stopped</option>
        </select>
        <span class="muted">${i.length} of ${e.length} services</span>
        <span class="spacer"></span>
        <button class="action" @click=${() => this.load("Services")}>Refresh</button>
      </div>
      <table><thead><tr><th>Service</th><th>Description</th><th>Startup</th><th>State</th><th>Dependencies</th><th></th></tr></thead>
      <tbody>${i.map((s) => {
      let r = s.state?.toLowerCase() === "running", o = s.start_mode?.toLowerCase() === "disabled", h = s.compatibility?.state === "not_applicable", l = (u, f) => this.openPalette(
        `${f} ${s.display_name || s.name}`,
        `Service: ${s.name}
Current state: ${s.state}
Startup: ${s.start_mode}`,
        "service",
        { name: s.name, action: u }
      );
      return d`
        <tr><td>${s.display_name || s.name}</td><td>${s.description || "No description reported."}</td>
          <td>${s.start_mode}</td><td>${s.state}${s.delayed_auto ? " \xB7 delayed auto" : ""}</td>
          <td>${(s.dependencies || []).join(", ") || "None"}</td>
          <td>
            <button class="action" ?disabled=${h && r}
              @click=${() => l(r ? "stop" : "start", r ? "Stop" : "Start")}>
              ${r ? "Stop" : "Start"}
            </button>
            <button class="action" ?disabled=${h && !o}
              @click=${() => l(o ? "enable" : "disable", o ? "Enable startup for" : "Disable")}>
              ${o ? "Enable" : "Disable"}
            </button>
            <button class="action" @click=${() => this.openPalette(
        s.display_name || s.name,
        [
          `Name: ${s.name}`,
          `Type: ${s.service_type || "Unknown"}`,
          `State: ${s.state}`,
          `Startup: ${s.start_mode}${s.delayed_auto ? " \xB7 delayed auto" : ""}`,
          `Dependencies: ${(s.dependencies || []).join(", ") || "None"}`,
          `Compatibility: ${s.compatibility?.reason || "No compatibility notes."}`,
          "",
          s.description || "No description reported."
        ].join(`
`)
      )}>Details</button>
          </td></tr>`;
    })}</tbody></table>`;
  }
  renderStartup() {
    let e = this.data?.items || [], t = [
      ["Startup items", e.filter((i) => i.provider !== "task")],
      ["Task Scheduler", e.filter((i) => i.provider === "task")]
    ];
    return d`${t.map(([i, s]) => d`
      <section style="margin-bottom: 24px">
        <h2>${i}</h2>
        <table><thead><tr><th>Item</th><th>Context</th><th>State</th><th>Source</th><th></th></tr></thead>
          <tbody>${s.map((r) => d`
            <tr><td>${r.name}</td><td>${r.target_exists === !1 ? "Broken reference" : "Available"}</td>
              <td>${r.enabled ? "Enabled" : "Disabled"}</td><td>${r.source}</td>
              <td>${r.can_toggle ? d`<button class="action" @click=${() => this.openPalette(
      `${r.enabled ? "Disable" : "Enable"} ${r.name}`,
      `${r.command || ""}
Source: ${r.source}`,
      "startup",
      { id: r.id, enabled: !r.enabled }
    )}>${r.enabled ? "Disable" : "Enable"}</button>` : d`<span class="chip">Read only</span>`}</td></tr>
          `)}</tbody>
        </table>
      </section>
    `)}`;
  }
  renderCleanup() {
    let e = this.data?.items || [], t = e.filter((s) => s.supported), i = (s) => this.openPalette(
      `Run ${s.length} cleanup action${s.length === 1 ? "" : "s"}`,
      s.map((r) => `${r.name}
  ${r.description}`).join(`

`) + `

Recent and locked files are excluded.`,
      "cleanup",
      { ids: s.map((r) => r.id) }
    );
    return d`
      <div class="toolbar"><button class="action" @click=${() => this.load("Cleanup")}>Refresh</button>
        <button class="action primary" ?disabled=${!t.length} @click=${() => i(t)}>Run all</button>
        <span>${t.length} compatible categories</span>
      </div>
      <div class="cleanup-grid">${e.map((s) => d`
        <article class="card cleanup-card ${s.supported ? "" : "unavailable"}">
          <span class="cleanup-info" tabindex="0" aria-label=${s.description}>i
            <span class="tooltip">${s.description}</span>
          </span>
          <div class="icon">${C(
      s.id === "recycle-bin" ? "trash" : s.id === "delivery-optimization" ? "sync" : s.id === "old-windows-temp" ? "windows" : s.id === "old-crash-dumps" ? "crash" : "files"
    )}</div>
          <h3>${s.name}</h3>
          <div class="details">${s.item_count == null ? "Size reported during cleanup" : `${s.item_count} items`}
            ${s.size_bytes == null ? "" : ` \xB7 ${Math.round(s.size_bytes / 1048576)} MB`}</div>
          <button class="action primary" ?disabled=${!s.supported} @click=${() => i([s])}>Run</button>
        </article>
      `)}</div>`;
  }
  renderBackups() {
    let e = this.data?.backups || [];
    return d`<table><thead><tr><th>Created</th><th>Source</th><th>Values</th><th>Complete</th><th>Path</th></tr></thead>
      <tbody>${e.map((t) => d`<tr><td>${t.created_at}</td><td>${t.source}</td>
        <td>${t.value_count ?? "-"}</td><td>${t.complete ? "yes" : "no"}</td><td class="muted">${t.path}</td></tr>`)}</tbody></table>`;
  }
  renderAudit() {
    return d`<table><thead><tr><th>Time</th><th>Operation</th><th>Result</th><th>Changes</th></tr></thead>
      <tbody>${(this.data?.entries || []).map((e) => d`<tr><td>${e.timestamp}</td><td>${e.operation}</td>
        <td>${e.result}</td><td class="muted">${JSON.stringify(e.changes)}</td></tr>`)}</tbody></table>`;
  }
  renderAbout() {
    return d`<article class="card"><h3>Windows Tweaks</h3>
      <p>Lit Web Components hosted in a native pywebview window, with all Windows operations kept in the Python service layer.</p>
      <p>Nothing is changed until an action is explicitly reviewed and confirmed.</p>
    </article>`;
  }
  renderPage() {
    return this.page === "Overview" ? this.renderOverview() : this.page === "Setup" ? this.renderSetup() : this.page === "Registry" ? this.renderRegistry() : this.page === "Apps" ? this.renderApps() : this.page === "Services" ? this.renderServices() : this.page === "Startup" ? this.renderStartup() : this.page === "Cleanup" ? this.renderCleanup() : this.page === "Registry backups" ? this.renderBackups() : this.page === "Audit log" ? this.renderAudit() : this.renderAbout();
  }
  render() {
    return d`
      <div class="shell">
        <aside>
          <img class="brand-icon" src="./brand-icon.png" alt="">
          <div class="brand">Windows Tweaks</div><div class="preview">DESKTOP PREVIEW</div>
          ${this.renderNavigation()}
        </aside>
        <main>
          <header>
            <div><h1>${this.page}</h1><div class="description">${Ne[this.page]}</div></div>
            ${this.updateInfo ? d`
              <button class="action update-button" @click=${() => this.openPalette(
      "Update available",
      [
        `An update is available on ${this.updateInfo.branch || "the current branch"}.`,
        "",
        `Current: ${(this.updateInfo.current_commit || "").slice(0, 12)}`,
        `Available: ${(this.updateInfo.remote_commit || "").slice(0, 12)}`,
        "",
        `Review it with: wintweaks update --branch ${this.updateInfo.branch || "dev"} --dry-run`,
        "Nothing is downloaded or installed automatically."
      ].join(`
`)
    )}>Update available</button>
            ` : ""}
          </header>
          <div class="status ${this.error ? "error" : ""}">${this.error || this.status || "Ready."}</div>
          <section class="section">${this.loading ? d`
            <div class="loader" role="status" aria-live="polite">
              Loading ${this.page}...
            </div>
          ` : this.renderPage()}</section>
        </main>
      </div>
      ${this.palette ? d`<div class="palette-layer">
        <div class="palette" role="dialog" aria-modal="true">
          <header><h2>${this.palette.title}</h2><kbd>Esc cancel</kbd></header>
          <div class="palette-content">${this.palette.text}</div>
          <div class="actions">
            ${this.palette.action ? d`
              <button class="action" @click=${() => this.cancelPalette()}>Cancel</button>
              <button class="action primary" @click=${() => this.confirmPalette()}>Confirm</button>
            ` : d`
              <button class="action primary" @click=${() => this.cancelPalette()}>Close</button>
            `}
          </div>
        </div>
      </div>` : ""}
    `;
  }
};
customElements.define("windows-tweaks-app", te);
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
lit-html/lit-html.js:
lit-element/lit-element.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
