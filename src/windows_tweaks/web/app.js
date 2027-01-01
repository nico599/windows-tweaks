// node_modules/@lit/reactive-element/css-tag.js
var U = globalThis, T = U.ShadowRoot && (U.ShadyCSS === void 0 || U.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, L = /* @__PURE__ */ Symbol(), X = /* @__PURE__ */ new WeakMap(), k = class {
  constructor(e, t, s) {
    if (this._$cssResult$ = !0, s !== L) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = e, this.t = t;
  }
  get styleSheet() {
    let e = this.o, t = this.t;
    if (T && e === void 0) {
      let s = t !== void 0 && t.length === 1;
      s && (e = X.get(t)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), s && X.set(t, e));
    }
    return e;
  }
  toString() {
    return this.cssText;
  }
}, ee = (a) => new k(typeof a == "string" ? a : a + "", void 0, L), j = (a, ...e) => {
  let t = a.length === 1 ? a[0] : e.reduce((s, i, n) => s + ((o) => {
    if (o._$cssResult$ === !0) return o.cssText;
    if (typeof o == "number") return o;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + o + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(i) + a[n + 1], a[0]);
  return new k(t, a, L);
}, te = (a, e) => {
  if (T) a.adoptedStyleSheets = e.map((t) => t instanceof CSSStyleSheet ? t : t.styleSheet);
  else for (let t of e) {
    let s = document.createElement("style"), i = U.litNonce;
    i !== void 0 && s.setAttribute("nonce", i), s.textContent = t.cssText, a.appendChild(s);
  }
}, D = T ? (a) => a : (a) => a instanceof CSSStyleSheet ? ((e) => {
  let t = "";
  for (let s of e.cssRules) t += s.cssText;
  return ee(t);
})(a) : a;

// node_modules/@lit/reactive-element/reactive-element.js
var { is: $e, defineProperty: ve, getOwnPropertyDescriptor: ye, getOwnPropertyNames: xe, getOwnPropertySymbols: _e, getPrototypeOf: we } = Object, H = globalThis, se = H.trustedTypes, Ae = se ? se.emptyScript : "", Se = H.reactiveElementPolyfillSupport, E = (a, e) => a, I = { toAttribute(a, e) {
  switch (e) {
    case Boolean:
      a = a ? Ae : null;
      break;
    case Object:
    case Array:
      a = a == null ? a : JSON.stringify(a);
  }
  return a;
}, fromAttribute(a, e) {
  let t = a;
  switch (e) {
    case Boolean:
      t = a !== null;
      break;
    case Number:
      t = a === null ? null : Number(a);
      break;
    case Object:
    case Array:
      try {
        t = JSON.parse(a);
      } catch {
        t = null;
      }
  }
  return t;
} }, re = (a, e) => !$e(a, e), ie = { attribute: !0, type: String, converter: I, reflect: !1, useDefault: !1, hasChanged: re };
Symbol.metadata ??= /* @__PURE__ */ Symbol("metadata"), H.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var m = class extends HTMLElement {
  static addInitializer(e) {
    this._$Ei(), (this.l ??= []).push(e);
  }
  static get observedAttributes() {
    return this.finalize(), this._$Eh && [...this._$Eh.keys()];
  }
  static createProperty(e, t = ie) {
    if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
      let s = /* @__PURE__ */ Symbol(), i = this.getPropertyDescriptor(e, s, t);
      i !== void 0 && ve(this.prototype, e, i);
    }
  }
  static getPropertyDescriptor(e, t, s) {
    let { get: i, set: n } = ye(this.prototype, e) ?? { get() {
      return this[t];
    }, set(o) {
      this[t] = o;
    } };
    return { get: i, set(o) {
      let p = i?.call(this);
      n?.call(this, o), this.requestUpdate(e, p, s);
    }, configurable: !0, enumerable: !0 };
  }
  static getPropertyOptions(e) {
    return this.elementProperties.get(e) ?? ie;
  }
  static _$Ei() {
    if (this.hasOwnProperty(E("elementProperties"))) return;
    let e = we(this);
    e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
  }
  static finalize() {
    if (this.hasOwnProperty(E("finalized"))) return;
    if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(E("properties"))) {
      let t = this.properties, s = [...xe(t), ..._e(t)];
      for (let i of s) this.createProperty(i, t[i]);
    }
    let e = this[Symbol.metadata];
    if (e !== null) {
      let t = litPropertyMetadata.get(e);
      if (t !== void 0) for (let [s, i] of t) this.elementProperties.set(s, i);
    }
    this._$Eh = /* @__PURE__ */ new Map();
    for (let [t, s] of this.elementProperties) {
      let i = this._$Eu(t, s);
      i !== void 0 && this._$Eh.set(i, t);
    }
    this.elementStyles = this.finalizeStyles(this.styles);
  }
  static finalizeStyles(e) {
    let t = [];
    if (Array.isArray(e)) {
      let s = new Set(e.flat(1 / 0).reverse());
      for (let i of s) t.unshift(D(i));
    } else e !== void 0 && t.push(D(e));
    return t;
  }
  static _$Eu(e, t) {
    let s = t.attribute;
    return s === !1 ? void 0 : typeof s == "string" ? s : typeof e == "string" ? e.toLowerCase() : void 0;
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
    for (let s of t.keys()) this.hasOwnProperty(s) && (e.set(s, this[s]), delete this[s]);
    e.size > 0 && (this._$Ep = e);
  }
  createRenderRoot() {
    let e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
    return te(e, this.constructor.elementStyles), e;
  }
  connectedCallback() {
    this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
  }
  enableUpdating(e) {
  }
  disconnectedCallback() {
    this._$EO?.forEach((e) => e.hostDisconnected?.());
  }
  attributeChangedCallback(e, t, s) {
    this._$AK(e, s);
  }
  _$ET(e, t) {
    let s = this.constructor.elementProperties.get(e), i = this.constructor._$Eu(e, s);
    if (i !== void 0 && s.reflect === !0) {
      let n = (s.converter?.toAttribute !== void 0 ? s.converter : I).toAttribute(t, s.type);
      this._$Em = e, n == null ? this.removeAttribute(i) : this.setAttribute(i, n), this._$Em = null;
    }
  }
  _$AK(e, t) {
    let s = this.constructor, i = s._$Eh.get(e);
    if (i !== void 0 && this._$Em !== i) {
      let n = s.getPropertyOptions(i), o = typeof n.converter == "function" ? { fromAttribute: n.converter } : n.converter?.fromAttribute !== void 0 ? n.converter : I;
      this._$Em = i;
      let p = o.fromAttribute(t, n.type);
      this[i] = p ?? this._$Ej?.get(i) ?? p, this._$Em = null;
    }
  }
  requestUpdate(e, t, s, i = !1, n) {
    if (e !== void 0) {
      let o = this.constructor;
      if (i === !1 && (n = this[e]), s ??= o.getPropertyOptions(e), !((s.hasChanged ?? re)(n, t) || s.useDefault && s.reflect && n === this._$Ej?.get(e) && !this.hasAttribute(o._$Eu(e, s)))) return;
      this.C(e, t, s);
    }
    this.isUpdatePending === !1 && (this._$ES = this._$EP());
  }
  C(e, t, { useDefault: s, reflect: i, wrapped: n }, o) {
    s && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, o ?? t ?? this[e]), n !== !0 || o !== void 0) || (this._$AL.has(e) || (this.hasUpdated || s || (t = void 0), this._$AL.set(e, t)), i === !0 && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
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
        for (let [i, n] of this._$Ep) this[i] = n;
        this._$Ep = void 0;
      }
      let s = this.constructor.elementProperties;
      if (s.size > 0) for (let [i, n] of s) {
        let { wrapped: o } = n, p = this[i];
        o !== !0 || this._$AL.has(i) || p === void 0 || this.C(i, void 0, n, p);
      }
    }
    let e = !1, t = this._$AL;
    try {
      e = this.shouldUpdate(t), e ? (this.willUpdate(t), this._$EO?.forEach((s) => s.hostUpdate?.()), this.update(t)) : this._$EM();
    } catch (s) {
      throw e = !1, this._$EM(), s;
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
m.elementStyles = [], m.shadowRootOptions = { mode: "open" }, m[E("elementProperties")] = /* @__PURE__ */ new Map(), m[E("finalized")] = /* @__PURE__ */ new Map(), Se?.({ ReactiveElement: m }), (H.reactiveElementVersions ??= []).push("2.1.2");

// node_modules/lit-html/lit-html.js
var Y = globalThis, ae = (a) => a, z = Y.trustedTypes, ne = z ? z.createPolicy("lit-html", { createHTML: (a) => a }) : void 0, he = "$lit$", $ = `lit$${Math.random().toFixed(9).slice(2)}$`, ue = "?" + $, ke = `<${ue}>`, _ = document, O = () => _.createComment(""), R = (a) => a === null || typeof a != "object" && typeof a != "function", F = Array.isArray, Ee = (a) => F(a) || typeof a?.[Symbol.iterator] == "function", V = `[ 	
\f\r]`, C = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, oe = /-->/g, le = />/g, y = RegExp(`>|${V}(?:([^\\s"'>=/]+)(${V}*=${V}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), de = /'/g, ce = /"/g, ge = /^(?:script|style|textarea|title)$/i, Z = (a) => (e, ...t) => ({ _$litType$: a, strings: e, values: t }), d = Z(1), g = Z(2), ze = Z(3), w = /* @__PURE__ */ Symbol.for("lit-noChange"), u = /* @__PURE__ */ Symbol.for("lit-nothing"), pe = /* @__PURE__ */ new WeakMap(), x = _.createTreeWalker(_, 129);
function fe(a, e) {
  if (!F(a) || !a.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return ne !== void 0 ? ne.createHTML(e) : e;
}
var Ce = (a, e) => {
  let t = a.length - 1, s = [], i, n = e === 2 ? "<svg>" : e === 3 ? "<math>" : "", o = C;
  for (let p = 0; p < t; p++) {
    let r = a[p], l, h, c = -1, f = 0;
    for (; f < r.length && (o.lastIndex = f, h = o.exec(r), h !== null); ) f = o.lastIndex, o === C ? h[1] === "!--" ? o = oe : h[1] !== void 0 ? o = le : h[2] !== void 0 ? (ge.test(h[2]) && (i = RegExp("</" + h[2], "g")), o = y) : h[3] !== void 0 && (o = y) : o === y ? h[0] === ">" ? (o = i ?? C, c = -1) : h[1] === void 0 ? c = -2 : (c = o.lastIndex - h[2].length, l = h[1], o = h[3] === void 0 ? y : h[3] === '"' ? ce : de) : o === ce || o === de ? o = y : o === oe || o === le ? o = C : (o = y, i = void 0);
    let b = o === y && a[p + 1].startsWith("/>") ? " " : "";
    n += o === C ? r + ke : c >= 0 ? (s.push(l), r.slice(0, c) + he + r.slice(c) + $ + b) : r + $ + (c === -2 ? p : b);
  }
  return [fe(a, n + (a[t] || "<?>") + (e === 2 ? "</svg>" : e === 3 ? "</math>" : "")), s];
}, P = class a {
  constructor({ strings: e, _$litType$: t }, s) {
    let i;
    this.parts = [];
    let n = 0, o = 0, p = e.length - 1, r = this.parts, [l, h] = Ce(e, t);
    if (this.el = a.createElement(l, s), x.currentNode = this.el.content, t === 2 || t === 3) {
      let c = this.el.content.firstChild;
      c.replaceWith(...c.childNodes);
    }
    for (; (i = x.nextNode()) !== null && r.length < p; ) {
      if (i.nodeType === 1) {
        if (i.hasAttributes()) for (let c of i.getAttributeNames()) if (c.endsWith(he)) {
          let f = h[o++], b = i.getAttribute(c).split($), N = /([.?@])?(.*)/.exec(f);
          r.push({ type: 1, index: n, name: N[2], strings: b, ctor: N[1] === "." ? W : N[1] === "?" ? J : N[1] === "@" ? q : S }), i.removeAttribute(c);
        } else c.startsWith($) && (r.push({ type: 6, index: n }), i.removeAttribute(c));
        if (ge.test(i.tagName)) {
          let c = i.textContent.split($), f = c.length - 1;
          if (f > 0) {
            i.textContent = z ? z.emptyScript : "";
            for (let b = 0; b < f; b++) i.append(c[b], O()), x.nextNode(), r.push({ type: 2, index: ++n });
            i.append(c[f], O());
          }
        }
      } else if (i.nodeType === 8) if (i.data === ue) r.push({ type: 2, index: n });
      else {
        let c = -1;
        for (; (c = i.data.indexOf($, c + 1)) !== -1; ) r.push({ type: 7, index: n }), c += $.length - 1;
      }
      n++;
    }
  }
  static createElement(e, t) {
    let s = _.createElement("template");
    return s.innerHTML = e, s;
  }
};
function A(a, e, t = a, s) {
  if (e === w) return e;
  let i = s !== void 0 ? t._$Co?.[s] : t._$Cl, n = R(e) ? void 0 : e._$litDirective$;
  return i?.constructor !== n && (i?._$AO?.(!1), n === void 0 ? i = void 0 : (i = new n(a), i._$AT(a, t, s)), s !== void 0 ? (t._$Co ??= [])[s] = i : t._$Cl = i), i !== void 0 && (e = A(a, i._$AS(a, e.values), i, s)), e;
}
var B = class {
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
    let { el: { content: t }, parts: s } = this._$AD, i = (e?.creationScope ?? _).importNode(t, !0);
    x.currentNode = i;
    let n = x.nextNode(), o = 0, p = 0, r = s[0];
    for (; r !== void 0; ) {
      if (o === r.index) {
        let l;
        r.type === 2 ? l = new M(n, n.nextSibling, this, e) : r.type === 1 ? l = new r.ctor(n, r.name, r.strings, this, e) : r.type === 6 && (l = new K(n, this, e)), this._$AV.push(l), r = s[++p];
      }
      o !== r?.index && (n = x.nextNode(), o++);
    }
    return x.currentNode = _, i;
  }
  p(e) {
    let t = 0;
    for (let s of this._$AV) s !== void 0 && (s.strings !== void 0 ? (s._$AI(e, s, t), t += s.strings.length - 2) : s._$AI(e[t])), t++;
  }
}, M = class a {
  get _$AU() {
    return this._$AM?._$AU ?? this._$Cv;
  }
  constructor(e, t, s, i) {
    this.type = 2, this._$AH = u, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = s, this.options = i, this._$Cv = i?.isConnected ?? !0;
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
    e = A(this, e, t), R(e) ? e === u || e == null || e === "" ? (this._$AH !== u && this._$AR(), this._$AH = u) : e !== this._$AH && e !== w && this._(e) : e._$litType$ !== void 0 ? this.$(e) : e.nodeType !== void 0 ? this.T(e) : Ee(e) ? this.k(e) : this._(e);
  }
  O(e) {
    return this._$AA.parentNode.insertBefore(e, this._$AB);
  }
  T(e) {
    this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
  }
  _(e) {
    this._$AH !== u && R(this._$AH) ? this._$AA.nextSibling.data = e : this.T(_.createTextNode(e)), this._$AH = e;
  }
  $(e) {
    let { values: t, _$litType$: s } = e, i = typeof s == "number" ? this._$AC(e) : (s.el === void 0 && (s.el = P.createElement(fe(s.h, s.h[0]), this.options)), s);
    if (this._$AH?._$AD === i) this._$AH.p(t);
    else {
      let n = new B(i, this), o = n.u(this.options);
      n.p(t), this.T(o), this._$AH = n;
    }
  }
  _$AC(e) {
    let t = pe.get(e.strings);
    return t === void 0 && pe.set(e.strings, t = new P(e)), t;
  }
  k(e) {
    F(this._$AH) || (this._$AH = [], this._$AR());
    let t = this._$AH, s, i = 0;
    for (let n of e) i === t.length ? t.push(s = new a(this.O(O()), this.O(O()), this, this.options)) : s = t[i], s._$AI(n), i++;
    i < t.length && (this._$AR(s && s._$AB.nextSibling, i), t.length = i);
  }
  _$AR(e = this._$AA.nextSibling, t) {
    for (this._$AP?.(!1, !0, t); e !== this._$AB; ) {
      let s = ae(e).nextSibling;
      ae(e).remove(), e = s;
    }
  }
  setConnected(e) {
    this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
  }
}, S = class {
  get tagName() {
    return this.element.tagName;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  constructor(e, t, s, i, n) {
    this.type = 1, this._$AH = u, this._$AN = void 0, this.element = e, this.name = t, this._$AM = i, this.options = n, s.length > 2 || s[0] !== "" || s[1] !== "" ? (this._$AH = Array(s.length - 1).fill(new String()), this.strings = s) : this._$AH = u;
  }
  _$AI(e, t = this, s, i) {
    let n = this.strings, o = !1;
    if (n === void 0) e = A(this, e, t, 0), o = !R(e) || e !== this._$AH && e !== w, o && (this._$AH = e);
    else {
      let p = e, r, l;
      for (e = n[0], r = 0; r < n.length - 1; r++) l = A(this, p[s + r], t, r), l === w && (l = this._$AH[r]), o ||= !R(l) || l !== this._$AH[r], l === u ? e = u : e !== u && (e += (l ?? "") + n[r + 1]), this._$AH[r] = l;
    }
    o && !i && this.j(e);
  }
  j(e) {
    e === u ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
  }
}, W = class extends S {
  constructor() {
    super(...arguments), this.type = 3;
  }
  j(e) {
    this.element[this.name] = e === u ? void 0 : e;
  }
}, J = class extends S {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(e) {
    this.element.toggleAttribute(this.name, !!e && e !== u);
  }
}, q = class extends S {
  constructor(e, t, s, i, n) {
    super(e, t, s, i, n), this.type = 5;
  }
  _$AI(e, t = this) {
    if ((e = A(this, e, t, 0) ?? u) === w) return;
    let s = this._$AH, i = e === u && s !== u || e.capture !== s.capture || e.once !== s.once || e.passive !== s.passive, n = e !== u && (s === u || i);
    i && this.element.removeEventListener(this.name, this, s), n && this.element.addEventListener(this.name, this, e), this._$AH = e;
  }
  handleEvent(e) {
    typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
  }
}, K = class {
  constructor(e, t, s) {
    this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = s;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  _$AI(e) {
    A(this, e);
  }
};
var Oe = Y.litHtmlPolyfillSupport;
Oe?.(P, M), (Y.litHtmlVersions ??= []).push("3.3.3");
var me = (a, e, t) => {
  let s = t?.renderBefore ?? e, i = s._$litPart$;
  if (i === void 0) {
    let n = t?.renderBefore ?? null;
    s._$litPart$ = i = new M(e.insertBefore(O(), n), n, void 0, t ?? {});
  }
  return i._$AI(a), i;
};

// node_modules/lit-element/lit-element.js
var G = globalThis, v = class extends m {
  constructor() {
    super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
  }
  createRenderRoot() {
    let e = super.createRenderRoot();
    return this.renderOptions.renderBefore ??= e.firstChild, e;
  }
  update(e) {
    let t = this.render();
    this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = me(t, this.renderRoot, this.renderOptions);
  }
  connectedCallback() {
    super.connectedCallback(), this._$Do?.setConnected(!0);
  }
  disconnectedCallback() {
    super.disconnectedCallback(), this._$Do?.setConnected(!1);
  }
  render() {
    return w;
  }
};
v._$litElement$ = !0, v.finalized = !0, G.litElementHydrateSupport?.({ LitElement: v });
var Re = G.litElementPolyfillSupport;
Re?.({ LitElement: v });
(G.litElementVersions ??= []).push("4.2.2");

// src/app.js
var Pe = [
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
], Me = {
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
function be(a) {
  let e = {
    home: g`<path d="m3 11 9-7 9 7"/><path d="M6 10v10h12V10"/><path d="M10 20v-6h4v6"/>`,
    sliders: g`<path d="M6 3v18M12 3v18M18 3v18"/><circle cx="6" cy="8" r="2"/><circle cx="12" cy="15" r="2"/><circle cx="18" cy="7" r="2"/>`,
    registry: g`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M10 9v12M10 14h10"/>`,
    apps: g`<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>`,
    services: g`<circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3"/>`,
    startup: g`<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4Z"/>`,
    cleanup: g`<path d="m5 20 7-7"/><path d="m10 11 7-7 4 4-7 7Z"/><path d="m15 6 4 4"/>`,
    backup: g`<path d="M4 8a8 8 0 1 1 1 9"/><path d="M4 4v5h5"/><path d="M12 8v5l3 2"/>`,
    audit: g`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m7 8 1 1 2-3M12 8h5M7 14l1 1 2-3M12 14h5M7 19h10"/>`,
    about: g`<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><circle cx="12" cy="7" r=".8" fill="currentColor"/>`
  };
  return g`<svg viewBox="0 0 24 24" aria-hidden="true">${e[a] || e.about}</svg>`;
}
var Q = class extends v {
  static properties = {
    page: { type: String },
    data: { type: Object },
    loading: { type: Boolean },
    error: { type: String },
    selected: { type: Object },
    palette: { type: Object },
    status: { type: String }
  };
  static styles = j`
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
    .shell { display: grid; grid-template-columns: 248px minmax(0, 1fr); min-height: 100vh; }
    aside {
      display: flex; flex-direction: column; padding: 22px 20px 18px;
      background: rgba(255, 255, 255, .96); border-right: 1px solid #e4e8ee;
    }
    .brand-icon {
      display: block; width: 62px; height: 62px; object-fit: contain;
      margin: 0 10px 8px;
      filter: drop-shadow(0 3px 5px rgba(3, 60, 125, .12));
    }
    .brand { font-size: 15px; font-weight: 750; margin: 0 10px 6px; }
    .preview {
      align-self: flex-start; margin: 0 10px 18px; padding: 5px 9px;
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
    main { min-width: 0; padding: 32px 32px 24px; display: flex; flex-direction: column; }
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
    .cleanup-card.unavailable { background: var(--surface-soft); color: var(--muted); box-shadow: none; }
    .cleanup-card .icon { width: 24px; height: 24px; color: var(--primary); margin-bottom: 9px; }
    .cleanup-card.unavailable .icon { color: var(--muted); }
    .cleanup-card .details { margin-top: 9px; color: var(--muted); font-size: 12px; }
    .cleanup-card button { margin-top: auto; align-self: flex-end; }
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
    super(), this.page = "Overview", this.data = null, this.loading = !0, this.error = "", this.status = "", this.selected = /* @__PURE__ */ new Set(), this.bulkOption = "", this.palette = null, this.handleKey = (e) => {
      this.palette && (e.key === "Escape" && this.cancelPalette(), e.key === "Enter" && this.confirmPalette());
    };
  }
  connectedCallback() {
    super.connectedCallback(), window.addEventListener("keydown", this.handleKey), window.pywebview?.api ? this.load(this.page) : window.addEventListener("pywebviewready", () => this.load(this.page), { once: !0 });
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
    try {
      this.loading = !0, this.error = "";
      let s = await window.pywebview.api.perform(e, t);
      return this.status = s.message || "Operation complete.", await this.load(this.page), s;
    } catch (s) {
      return this.error = String(s), this.status = "Operation failed.", null;
    } finally {
      this.loading = !1;
    }
  }
  openPalette(e, t, s, i) {
    this.palette = { title: e, text: t, action: s, payload: i };
  }
  cancelPalette() {
    this.palette = null;
  }
  async confirmPalette() {
    if (!this.palette) return;
    let { action: e, payload: t } = this.palette;
    this.palette = null, await this.perform(e, t);
  }
  renderNavigation() {
    let e = "";
    return d`<nav>${Pe.map((t) => {
      let s = t.group !== e ? d`<div class="nav-group">${t.group}</div>` : "";
      return e = t.group, d`
        ${s}
        <button
          class=${this.page === t.name ? "active" : ""}
          aria-current=${this.page === t.name ? "page" : "false"}
          @click=${() => this.load(t.name)}
        >${be(t.icon)}<span>${t.name}</span></button>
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
    return d`<div class="overview-grid">${e.map(([t, s, i]) => d`
      <article class="card"><h3>${t}</h3><p class="muted">${s}</p><p>${i}</p>
        <button class="action" @click=${() => this.load(t)}>Open ${t}</button>
      </article>
    `)}</div>`;
  }
  renderSetup() {
    let e = this.data?.preferences || {};
    return d`
      <div class="setup-list">
        ${Object.entries(e).map(([t, s]) => d`
          <label class="preference"><span>${t.replaceAll("_", " ")}</span>
            <input type="checkbox" ?checked=${s}
              @change=${(i) => {
      this.data.preferences[t] = i.target.checked, this.requestUpdate();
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
    let e = this.data?.results || [], t = e.filter((r) => r.selected_for_apply), s = e.flatMap(
      (r) => (r.values || []).map((l) => ({
        key: `${r.id}\0${l.name}`,
        item: r,
        value: l
      }))
    ), i = s.filter((r) => this.selected.has(r.key)), n = i.length ? (i[0].value.options || []).filter(
      (r) => i.every(
        (l) => (l.value.options || []).some(
          (h) => JSON.stringify(h.value) === JSON.stringify(r.value)
        )
      )
    ) : [], o = (r) => {
      this.selected.has(r) ? this.selected.delete(r) : this.selected.add(r), this.selected = new Set(this.selected), this.bulkOption = "";
    }, p = (r, l) => {
      this.perform("set_registry_values", {
        values: [{
          tweak_id: r.item.id,
          name: r.value.name,
          value: l
        }]
      });
    };
    return d`
      <div class="toolbar">
        <button class="action" @click=${() => this.load("Registry")}>Refresh</button>
        <button class="action" ?disabled=${!i.length} @click=${() => this.perform(
      "registry_selection",
      { ids: [...new Set(i.map((r) => r.item.id))], selected: !0 }
    )}>Include selected</button>
        <button class="action" ?disabled=${!i.length} @click=${() => this.perform(
      "registry_selection",
      { ids: [...new Set(i.map((r) => r.item.id))], selected: !1 }
    )}>Exclude selected</button>
        ${i.length ? d`
          <span class="muted">${i.length} selected</span>
          <select ?disabled=${!n.length}
            @change=${(r) => {
      this.bulkOption = r.target.value, this.requestUpdate();
    }}>
            <option value="">Choose common option</option>
            ${n.map((r) => d`
              <option value=${JSON.stringify(r.value)}>${r.label}</option>
            `)}
          </select>
          <button class="action" ?disabled=${!this.bulkOption} @click=${() => this.perform(
      "set_registry_values",
      {
        values: i.map((r) => ({
          tweak_id: r.item.id,
          name: r.value.name,
          value: JSON.parse(this.bulkOption)
        }))
      }
    )}>Apply option</button>
        ` : ""}
        <span class="spacer"></span>
        <button class="action primary" ?disabled=${!t.length} @click=${() => this.openPalette(
      "Apply registry selection",
      t.map((r) => `${r.id}: ${r.status}`).join(`
`),
      "apply_registry",
      { ids: t.map((r) => r.id) }
    )}>Preview and apply</button>
      </div>
      <table><thead><tr>
        <th><input type="checkbox"
          .checked=${s.length > 0 && this.selected.size === s.length}
          @change=${(r) => {
      this.selected = r.target.checked ? new Set(s.map((l) => l.key)) : /* @__PURE__ */ new Set(), this.bulkOption = "";
    }}></th>
        <th>Tweak</th><th>Value</th><th>Current</th><th>Configured</th><th>Option</th><th>Status</th>
      </tr></thead>
        <tbody>${s.map((r) => d`
          <tr class=${this.selected.has(r.key) ? "selected" : ""}>
            <td><input type="checkbox" .checked=${this.selected.has(r.key)}
              @change=${() => o(r.key)}></td>
            <td>${r.item.description || r.item.id}</td><td>${r.value.name || "(Default)"}</td>
            <td>${JSON.stringify(r.value.current)}</td><td>${JSON.stringify(r.value.desired)}</td>
            <td>${r.value.options?.length ? d`
              <select @change=${(l) => p(r, JSON.parse(l.target.value))}>
                ${r.value.options.map((l) => d`
                  <option value=${JSON.stringify(l.value)}
                    ?selected=${JSON.stringify(l.value) === JSON.stringify(r.value.desired)}>
                    ${l.label}
                  </option>
                `)}
              </select>
            ` : d`<span class="muted">—</span>`}</td>
            <td>${r.value.status}</td></tr>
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
    return d`<table><thead><tr><th>Service</th><th>Description</th><th>Startup</th><th>State</th><th>Dependencies</th></tr></thead>
      <tbody>${(this.data?.items || []).map((e) => d`
        <tr><td>${e.display_name || e.name}</td><td>${e.description || "No description reported."}</td>
          <td>${e.start_mode}</td><td>${e.state}${e.delayed_auto ? " \xB7 delayed auto" : ""}</td>
          <td>${(e.dependencies || []).join(", ") || "None"}</td></tr>
      `)}</tbody></table>`;
  }
  renderStartup() {
    return d`<table><thead><tr><th>Item</th><th>Context</th><th>State</th><th>Source</th><th></th></tr></thead>
      <tbody>${(this.data?.items || []).map((e) => d`
        <tr><td>${e.name}</td><td>${e.target_exists === !1 ? "Broken reference" : "Available"}</td>
          <td>${e.enabled ? "Enabled" : "Disabled"}</td><td>${e.source}</td>
          <td>${e.can_toggle ? d`<button class="action" @click=${() => this.openPalette(
      `${e.enabled ? "Disable" : "Enable"} ${e.name}`,
      `${e.command || ""}
Source: ${e.source}`,
      "startup",
      { id: e.id, enabled: !e.enabled }
    )}>${e.enabled ? "Disable" : "Enable"}</button>` : d`<span class="chip">Read only</span>`}</td></tr>
      `)}</tbody></table>`;
  }
  renderCleanup() {
    let e = this.data?.items || [], t = e.filter((i) => i.supported), s = (i) => this.openPalette(
      `Run ${i.length} cleanup action${i.length === 1 ? "" : "s"}`,
      i.map((n) => `${n.name}
  ${n.description}`).join(`

`) + `

Recent and locked files are excluded.`,
      "cleanup",
      { ids: i.map((n) => n.id) }
    );
    return d`
      <div class="toolbar"><button class="action" @click=${() => this.load("Cleanup")}>Refresh</button>
        <button class="action primary" ?disabled=${!t.length} @click=${() => s(t)}>Run all</button>
        <span>${t.length} compatible categories</span>
      </div>
      <div class="cleanup-grid">${e.map((i) => d`
        <article class="card cleanup-card ${i.supported ? "" : "unavailable"}">
          <div class="icon">${be(i.id === "recycle-bin" ? "cleanup" : i.id === "delivery-optimization" ? "services" : "cleanup")}</div>
          <h3>${i.name}</h3><p>${i.description}</p>
          <div class="details">${i.item_count == null ? "Size reported during cleanup" : `${i.item_count} items`}
            ${i.size_bytes == null ? "" : ` \xB7 ${Math.round(i.size_bytes / 1048576)} MB`}</div>
          <button class="action primary" ?disabled=${!i.supported} @click=${() => s([i])}>Run</button>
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
          <header><div><h1>${this.page}</h1><div class="description">${Me[this.page]}</div></div></header>
          <div class="status ${this.error ? "error" : ""}">${this.error || this.status || "Ready."}</div>
          <section class="section">${this.loading ? d`<span class="muted">Loading...</span>` : this.renderPage()}</section>
        </main>
      </div>
      ${this.palette ? d`<div class="palette-layer">
        <div class="palette" role="dialog" aria-modal="true">
          <header><h2>${this.palette.title}</h2><kbd>Esc cancel</kbd></header>
          <div class="palette-content">${this.palette.text}</div>
          <div class="actions">
            <button class="action" @click=${() => this.cancelPalette()}>Cancel</button>
            <button class="action primary" @click=${() => this.confirmPalette()}>Confirm</button>
          </div>
        </div>
      </div>` : ""}
    `;
  }
};
customElements.define("windows-tweaks-app", Q);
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
