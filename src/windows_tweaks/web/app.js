// node_modules/@lit/reactive-element/css-tag.js
var T = globalThis, F = T.ShadowRoot && (T.ShadyCSS === void 0 || T.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, V = /* @__PURE__ */ Symbol(), ce = /* @__PURE__ */ new WeakMap(), z = class {
  constructor(e, t, i) {
    if (this._$cssResult$ = !0, i !== V) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = e, this.t = t;
  }
  get styleSheet() {
    let e = this.o, t = this.t;
    if (F && e === void 0) {
      let i = t !== void 0 && t.length === 1;
      i && (e = ce.get(t)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), i && ce.set(t, e));
    }
    return e;
  }
  toString() {
    return this.cssText;
  }
}, de = (r) => new z(typeof r == "string" ? r : r + "", void 0, V), Q = (r, ...e) => {
  let t = r.length === 1 ? r[0] : e.reduce((i, a, s) => i + ((l) => {
    if (l._$cssResult$ === !0) return l.cssText;
    if (typeof l == "number") return l;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + l + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(a) + r[s + 1], r[0]);
  return new z(t, r, V);
}, he = (r, e) => {
  if (F) r.adoptedStyleSheets = e.map((t) => t instanceof CSSStyleSheet ? t : t.styleSheet);
  else for (let t of e) {
    let i = document.createElement("style"), a = T.litNonce;
    a !== void 0 && i.setAttribute("nonce", a), i.textContent = t.cssText, r.appendChild(i);
  }
}, Y = F ? (r) => r : (r) => r instanceof CSSStyleSheet ? ((e) => {
  let t = "";
  for (let i of e.cssRules) t += i.cssText;
  return de(t);
})(r) : r;

// node_modules/@lit/reactive-element/reactive-element.js
var { is: ze, defineProperty: Le, getOwnPropertyDescriptor: Oe, getOwnPropertyNames: Ie, getOwnPropertySymbols: Ne, getPrototypeOf: Re } = Object, j = globalThis, ue = j.trustedTypes, Ue = ue ? ue.emptyScript : "", De = j.reactiveElementPolyfillSupport, L = (r, e) => r, K = { toAttribute(r, e) {
  switch (e) {
    case Boolean:
      r = r ? Ue : null;
      break;
    case Object:
    case Array:
      r = r == null ? r : JSON.stringify(r);
  }
  return r;
}, fromAttribute(r, e) {
  let t = r;
  switch (e) {
    case Boolean:
      t = r !== null;
      break;
    case Number:
      t = r === null ? null : Number(r);
      break;
    case Object:
    case Array:
      try {
        t = JSON.parse(r);
      } catch {
        t = null;
      }
  }
  return t;
} }, me = (r, e) => !ze(r, e), ge = { attribute: !0, type: String, converter: K, reflect: !1, useDefault: !1, hasChanged: me };
Symbol.metadata ??= /* @__PURE__ */ Symbol("metadata"), j.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var w = class extends HTMLElement {
  static addInitializer(e) {
    this._$Ei(), (this.l ??= []).push(e);
  }
  static get observedAttributes() {
    return this.finalize(), this._$Eh && [...this._$Eh.keys()];
  }
  static createProperty(e, t = ge) {
    if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
      let i = /* @__PURE__ */ Symbol(), a = this.getPropertyDescriptor(e, i, t);
      a !== void 0 && Le(this.prototype, e, a);
    }
  }
  static getPropertyDescriptor(e, t, i) {
    let { get: a, set: s } = Oe(this.prototype, e) ?? { get() {
      return this[t];
    }, set(l) {
      this[t] = l;
    } };
    return { get: a, set(l) {
      let p = a?.call(this);
      s?.call(this, l), this.requestUpdate(e, p, i);
    }, configurable: !0, enumerable: !0 };
  }
  static getPropertyOptions(e) {
    return this.elementProperties.get(e) ?? ge;
  }
  static _$Ei() {
    if (this.hasOwnProperty(L("elementProperties"))) return;
    let e = Re(this);
    e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
  }
  static finalize() {
    if (this.hasOwnProperty(L("finalized"))) return;
    if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(L("properties"))) {
      let t = this.properties, i = [...Ie(t), ...Ne(t)];
      for (let a of i) this.createProperty(a, t[a]);
    }
    let e = this[Symbol.metadata];
    if (e !== null) {
      let t = litPropertyMetadata.get(e);
      if (t !== void 0) for (let [i, a] of t) this.elementProperties.set(i, a);
    }
    this._$Eh = /* @__PURE__ */ new Map();
    for (let [t, i] of this.elementProperties) {
      let a = this._$Eu(t, i);
      a !== void 0 && this._$Eh.set(a, t);
    }
    this.elementStyles = this.finalizeStyles(this.styles);
  }
  static finalizeStyles(e) {
    let t = [];
    if (Array.isArray(e)) {
      let i = new Set(e.flat(1 / 0).reverse());
      for (let a of i) t.unshift(Y(a));
    } else e !== void 0 && t.push(Y(e));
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
    return he(e, this.constructor.elementStyles), e;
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
    let i = this.constructor.elementProperties.get(e), a = this.constructor._$Eu(e, i);
    if (a !== void 0 && i.reflect === !0) {
      let s = (i.converter?.toAttribute !== void 0 ? i.converter : K).toAttribute(t, i.type);
      this._$Em = e, s == null ? this.removeAttribute(a) : this.setAttribute(a, s), this._$Em = null;
    }
  }
  _$AK(e, t) {
    let i = this.constructor, a = i._$Eh.get(e);
    if (a !== void 0 && this._$Em !== a) {
      let s = i.getPropertyOptions(a), l = typeof s.converter == "function" ? { fromAttribute: s.converter } : s.converter?.fromAttribute !== void 0 ? s.converter : K;
      this._$Em = a;
      let p = l.fromAttribute(t, s.type);
      this[a] = p ?? this._$Ej?.get(a) ?? p, this._$Em = null;
    }
  }
  requestUpdate(e, t, i, a = !1, s) {
    if (e !== void 0) {
      let l = this.constructor;
      if (a === !1 && (s = this[e]), i ??= l.getPropertyOptions(e), !((i.hasChanged ?? me)(s, t) || i.useDefault && i.reflect && s === this._$Ej?.get(e) && !this.hasAttribute(l._$Eu(e, i)))) return;
      this.C(e, t, i);
    }
    this.isUpdatePending === !1 && (this._$ES = this._$EP());
  }
  C(e, t, { useDefault: i, reflect: a, wrapped: s }, l) {
    i && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, l ?? t ?? this[e]), s !== !0 || l !== void 0) || (this._$AL.has(e) || (this.hasUpdated || i || (t = void 0), this._$AL.set(e, t)), a === !0 && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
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
        for (let [a, s] of this._$Ep) this[a] = s;
        this._$Ep = void 0;
      }
      let i = this.constructor.elementProperties;
      if (i.size > 0) for (let [a, s] of i) {
        let { wrapped: l } = s, p = this[a];
        l !== !0 || this._$AL.has(a) || p === void 0 || this.C(a, void 0, s, p);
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
w.elementStyles = [], w.shadowRootOptions = { mode: "open" }, w[L("elementProperties")] = /* @__PURE__ */ new Map(), w[L("finalized")] = /* @__PURE__ */ new Map(), De?.({ ReactiveElement: w }), (j.reactiveElementVersions ??= []).push("2.1.2");

// node_modules/lit-html/lit-html.js
var ie = globalThis, ve = (r) => r, B = ie.trustedTypes, fe = B ? B.createPolicy("lit-html", { createHTML: (r) => r }) : void 0, ke = "$lit$", k = `lit$${Math.random().toFixed(9).slice(2)}$`, _e = "?" + k, Te = `<${_e}>`, M = document, I = () => M.createComment(""), N = (r) => r === null || typeof r != "object" && typeof r != "function", ae = Array.isArray, Fe = (r) => ae(r) || typeof r?.[Symbol.iterator] == "function", G = `[ 	
\f\r]`, O = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, be = /-->/g, ye = />/g, S = RegExp(`>|${G}(?:([^\\s"'>=/]+)(${G}*=${G}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), xe = /'/g, $e = /"/g, Se = /^(?:script|style|textarea|title)$/i, se = (r) => (e, ...t) => ({ _$litType$: r, strings: e, values: t }), d = se(1), m = se(2), et = se(3), C = /* @__PURE__ */ Symbol.for("lit-noChange"), y = /* @__PURE__ */ Symbol.for("lit-nothing"), we = /* @__PURE__ */ new WeakMap(), A = M.createTreeWalker(M, 129);
function Ae(r, e) {
  if (!ae(r) || !r.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return fe !== void 0 ? fe.createHTML(e) : e;
}
var je = (r, e) => {
  let t = r.length - 1, i = [], a, s = e === 2 ? "<svg>" : e === 3 ? "<math>" : "", l = O;
  for (let p = 0; p < t; p++) {
    let h = r[p], u, n, c = -1, o = 0;
    for (; o < h.length && (l.lastIndex = o, n = l.exec(h), n !== null); ) o = l.lastIndex, l === O ? n[1] === "!--" ? l = be : n[1] !== void 0 ? l = ye : n[2] !== void 0 ? (Se.test(n[2]) && (a = RegExp("</" + n[2], "g")), l = S) : n[3] !== void 0 && (l = S) : l === S ? n[0] === ">" ? (l = a ?? O, c = -1) : n[1] === void 0 ? c = -2 : (c = l.lastIndex - n[2].length, u = n[1], l = n[3] === void 0 ? S : n[3] === '"' ? $e : xe) : l === $e || l === xe ? l = S : l === be || l === ye ? l = O : (l = S, a = void 0);
    let g = l === S && r[p + 1].startsWith("/>") ? " " : "";
    s += l === O ? h + Te : c >= 0 ? (i.push(u), h.slice(0, c) + ke + h.slice(c) + k + g) : h + k + (c === -2 ? p : g);
  }
  return [Ae(r, s + (r[t] || "<?>") + (e === 2 ? "</svg>" : e === 3 ? "</math>" : "")), i];
}, R = class r {
  constructor({ strings: e, _$litType$: t }, i) {
    let a;
    this.parts = [];
    let s = 0, l = 0, p = e.length - 1, h = this.parts, [u, n] = je(e, t);
    if (this.el = r.createElement(u, i), A.currentNode = this.el.content, t === 2 || t === 3) {
      let c = this.el.content.firstChild;
      c.replaceWith(...c.childNodes);
    }
    for (; (a = A.nextNode()) !== null && h.length < p; ) {
      if (a.nodeType === 1) {
        if (a.hasAttributes()) for (let c of a.getAttributeNames()) if (c.endsWith(ke)) {
          let o = n[l++], g = a.getAttribute(c).split(k), f = /([.?@])?(.*)/.exec(o);
          h.push({ type: 1, index: s, name: f[2], strings: g, ctor: f[1] === "." ? Z : f[1] === "?" ? X : f[1] === "@" ? ee : E }), a.removeAttribute(c);
        } else c.startsWith(k) && (h.push({ type: 6, index: s }), a.removeAttribute(c));
        if (Se.test(a.tagName)) {
          let c = a.textContent.split(k), o = c.length - 1;
          if (o > 0) {
            a.textContent = B ? B.emptyScript : "";
            for (let g = 0; g < o; g++) a.append(c[g], I()), A.nextNode(), h.push({ type: 2, index: ++s });
            a.append(c[o], I());
          }
        }
      } else if (a.nodeType === 8) if (a.data === _e) h.push({ type: 2, index: s });
      else {
        let c = -1;
        for (; (c = a.data.indexOf(k, c + 1)) !== -1; ) h.push({ type: 7, index: s }), c += k.length - 1;
      }
      s++;
    }
  }
  static createElement(e, t) {
    let i = M.createElement("template");
    return i.innerHTML = e, i;
  }
};
function P(r, e, t = r, i) {
  if (e === C) return e;
  let a = i !== void 0 ? t._$Co?.[i] : t._$Cl, s = N(e) ? void 0 : e._$litDirective$;
  return a?.constructor !== s && (a?._$AO?.(!1), s === void 0 ? a = void 0 : (a = new s(r), a._$AT(r, t, i)), i !== void 0 ? (t._$Co ??= [])[i] = a : t._$Cl = a), a !== void 0 && (e = P(r, a._$AS(r, e.values), a, i)), e;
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
    let { el: { content: t }, parts: i } = this._$AD, a = (e?.creationScope ?? M).importNode(t, !0);
    A.currentNode = a;
    let s = A.nextNode(), l = 0, p = 0, h = i[0];
    for (; h !== void 0; ) {
      if (l === h.index) {
        let u;
        h.type === 2 ? u = new U(s, s.nextSibling, this, e) : h.type === 1 ? u = new h.ctor(s, h.name, h.strings, this, e) : h.type === 6 && (u = new te(s, this, e)), this._$AV.push(u), h = i[++p];
      }
      l !== h?.index && (s = A.nextNode(), l++);
    }
    return A.currentNode = M, a;
  }
  p(e) {
    let t = 0;
    for (let i of this._$AV) i !== void 0 && (i.strings !== void 0 ? (i._$AI(e, i, t), t += i.strings.length - 2) : i._$AI(e[t])), t++;
  }
}, U = class r {
  get _$AU() {
    return this._$AM?._$AU ?? this._$Cv;
  }
  constructor(e, t, i, a) {
    this.type = 2, this._$AH = y, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = i, this.options = a, this._$Cv = a?.isConnected ?? !0;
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
    e = P(this, e, t), N(e) ? e === y || e == null || e === "" ? (this._$AH !== y && this._$AR(), this._$AH = y) : e !== this._$AH && e !== C && this._(e) : e._$litType$ !== void 0 ? this.$(e) : e.nodeType !== void 0 ? this.T(e) : Fe(e) ? this.k(e) : this._(e);
  }
  O(e) {
    return this._$AA.parentNode.insertBefore(e, this._$AB);
  }
  T(e) {
    this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
  }
  _(e) {
    this._$AH !== y && N(this._$AH) ? this._$AA.nextSibling.data = e : this.T(M.createTextNode(e)), this._$AH = e;
  }
  $(e) {
    let { values: t, _$litType$: i } = e, a = typeof i == "number" ? this._$AC(e) : (i.el === void 0 && (i.el = R.createElement(Ae(i.h, i.h[0]), this.options)), i);
    if (this._$AH?._$AD === a) this._$AH.p(t);
    else {
      let s = new J(a, this), l = s.u(this.options);
      s.p(t), this.T(l), this._$AH = s;
    }
  }
  _$AC(e) {
    let t = we.get(e.strings);
    return t === void 0 && we.set(e.strings, t = new R(e)), t;
  }
  k(e) {
    ae(this._$AH) || (this._$AH = [], this._$AR());
    let t = this._$AH, i, a = 0;
    for (let s of e) a === t.length ? t.push(i = new r(this.O(I()), this.O(I()), this, this.options)) : i = t[a], i._$AI(s), a++;
    a < t.length && (this._$AR(i && i._$AB.nextSibling, a), t.length = a);
  }
  _$AR(e = this._$AA.nextSibling, t) {
    for (this._$AP?.(!1, !0, t); e !== this._$AB; ) {
      let i = ve(e).nextSibling;
      ve(e).remove(), e = i;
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
  constructor(e, t, i, a, s) {
    this.type = 1, this._$AH = y, this._$AN = void 0, this.element = e, this.name = t, this._$AM = a, this.options = s, i.length > 2 || i[0] !== "" || i[1] !== "" ? (this._$AH = Array(i.length - 1).fill(new String()), this.strings = i) : this._$AH = y;
  }
  _$AI(e, t = this, i, a) {
    let s = this.strings, l = !1;
    if (s === void 0) e = P(this, e, t, 0), l = !N(e) || e !== this._$AH && e !== C, l && (this._$AH = e);
    else {
      let p = e, h, u;
      for (e = s[0], h = 0; h < s.length - 1; h++) u = P(this, p[i + h], t, h), u === C && (u = this._$AH[h]), l ||= !N(u) || u !== this._$AH[h], u === y ? e = y : e !== y && (e += (u ?? "") + s[h + 1]), this._$AH[h] = u;
    }
    l && !a && this.j(e);
  }
  j(e) {
    e === y ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
  }
}, Z = class extends E {
  constructor() {
    super(...arguments), this.type = 3;
  }
  j(e) {
    this.element[this.name] = e === y ? void 0 : e;
  }
}, X = class extends E {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(e) {
    this.element.toggleAttribute(this.name, !!e && e !== y);
  }
}, ee = class extends E {
  constructor(e, t, i, a, s) {
    super(e, t, i, a, s), this.type = 5;
  }
  _$AI(e, t = this) {
    if ((e = P(this, e, t, 0) ?? y) === C) return;
    let i = this._$AH, a = e === y && i !== y || e.capture !== i.capture || e.once !== i.once || e.passive !== i.passive, s = e !== y && (i === y || a);
    a && this.element.removeEventListener(this.name, this, i), s && this.element.addEventListener(this.name, this, e), this._$AH = e;
  }
  handleEvent(e) {
    typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
  }
}, te = class {
  constructor(e, t, i) {
    this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = i;
  }
  get _$AU() {
    return this._$AM._$AU;
  }
  _$AI(e) {
    P(this, e);
  }
};
var Be = ie.litHtmlPolyfillSupport;
Be?.(R, U), (ie.litHtmlVersions ??= []).push("3.3.3");
var Me = (r, e, t) => {
  let i = t?.renderBefore ?? e, a = i._$litPart$;
  if (a === void 0) {
    let s = t?.renderBefore ?? null;
    i._$litPart$ = a = new U(e.insertBefore(I(), s), s, void 0, t ?? {});
  }
  return a._$AI(r), a;
};

// node_modules/lit-element/lit-element.js
var re = globalThis, _ = class extends w {
  constructor() {
    super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
  }
  createRenderRoot() {
    let e = super.createRenderRoot();
    return this.renderOptions.renderBefore ??= e.firstChild, e;
  }
  update(e) {
    let t = this.render();
    this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = Me(t, this.renderRoot, this.renderOptions);
  }
  connectedCallback() {
    super.connectedCallback(), this._$Do?.setConnected(!0);
  }
  disconnectedCallback() {
    super.disconnectedCallback(), this._$Do?.setConnected(!1);
  }
  render() {
    return C;
  }
};
_._$litElement$ = !0, _.finalized = !0, re.litElementHydrateSupport?.({ LitElement: _ });
var We = re.litElementPolyfillSupport;
We?.({ LitElement: _ });
(re.litElementVersions ??= []).push("4.2.2");

// src/app.js
var He = [
  { name: "Overview", icon: "home", group: "HOME" },
  { name: "Setup", icon: "sliders", group: "CONFIGURE" },
  { name: "Registry", icon: "registry", group: "SYSTEM" },
  { name: "Apps", icon: "apps", group: "SYSTEM" },
  { name: "Visual effects", icon: "visual-effects", group: "PERFORMANCE" },
  { name: "Power & sleep", icon: "power", group: "PERFORMANCE" },
  { name: "Services", icon: "services", group: "PERFORMANCE" },
  { name: "Startup", icon: "startup", group: "PERFORMANCE" },
  { name: "Cleanup", icon: "cleanup", group: "PERFORMANCE" },
  { name: "Registry backups", icon: "backup", group: "RECOVERY" },
  { name: "Audit log", icon: "audit", group: "RECOVERY" },
  { name: "About", icon: "about", group: "HELP" }
], qe = {
  Overview: "Review saved choices, planned changes, and recovery options.",
  Setup: "Choose what to preserve, then review suggested changes.",
  Registry: "Review human-readable registry changes and their technical values.",
  Apps: "Decide which installed apps to keep, protect, or remove.",
  Services: "Inspect installed Windows services without changing them.",
  "Visual effects": "Review and change Windows rendering and animation preferences.",
  "Power & sleep": "Choose the active power plan and configure inactivity timeouts.",
  Startup: "Review startup entries and reversible startup changes.",
  Cleanup: "Review and run safe Windows-owned cleanup categories.",
  "Registry backups": "Restore, export, or import registry backups.",
  "Audit log": "Review commands executed and changes recorded locally.",
  About: "Learn about the desktop application and its safety model."
}, $ = [
  {
    key: "use_office_365",
    title: "Microsoft 365 and Office",
    description: "Choose whether Windows Tweaks should preserve Microsoft 365, Office apps, and the Office Hub.",
    yes: "I use Office or Microsoft 365",
    no: "I do not rely on Office here"
  },
  {
    key: "use_onedrive",
    title: "OneDrive",
    description: "OneDrive backup and folder-sync settings stay protected when you answer that you use it.",
    yes: "I use OneDrive",
    no: "I do not use OneDrive backup"
  },
  {
    key: "use_teams",
    title: "Microsoft Teams",
    description: "Tell Windows Tweaks whether Teams should remain available and keep its startup behavior.",
    yes: "I use Microsoft Teams",
    no: "I do not use Teams"
  },
  {
    key: "use_windows_search",
    title: "Windows Search",
    description: "Search protects indexing and the Windows Search service. Select this if you rely on Start, Outlook, or File Explorer search.",
    yes: "I rely on Windows Search",
    no: "Basic search is enough for me"
  },
  {
    key: "use_windows_update",
    title: "Windows Update behavior",
    description: "Choose whether Windows Tweaks should leave your current update policy alone or allow its recommended download-and-notify policy.",
    yes: "Keep my current Windows Update behavior",
    no: "Use the recommended download-and-notify policy",
    inverted: !0
  },
  {
    key: "use_copilot",
    title: "Windows Copilot",
    description: "Choose whether Windows Copilot-related settings should be protected.",
    yes: "I use Copilot",
    no: "I do not use Copilot"
  },
  {
    key: "use_xbox",
    title: "Gaming and Xbox features",
    description: "Protect Xbox services, Game Bar, and gaming features if you use them.",
    yes: "I use Xbox or Game Bar",
    no: "I do not use gaming features"
  }
];
function v(r) {
  let e = {
    home: m`<path d="m3 11 9-7 9 7"/><path d="M6 10v10h12V10"/><path d="M10 20v-6h4v6"/>`,
    sliders: m`<path d="M6 3v18M12 3v18M18 3v18"/><circle cx="6" cy="8" r="2"/><circle cx="12" cy="15" r="2"/><circle cx="18" cy="7" r="2"/>`,
    registry: m`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M10 9v12M10 14h10"/>`,
    apps: m`<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>`,
    services: m`<circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M19 5l-3 3M8 16l-3 3"/>`,
    "visual-effects": m`<rect x="3" y="4" width="18" height="14" rx="2"/><path d="M8 21h8M12 18v3M7 8l2 2-2 2M12 8h5M12 12h5"/>`,
    power: m`<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M21 10h2v4h-2M7 10v4M11 10v4M15 10v4"/>`,
    cpu: m`<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/><rect x="9" y="9" width="6" height="6" rx="1"/>`,
    memory: m`<rect x="3" y="7" width="18" height="10" rx="2"/><path d="M7 10v4M11 10v4M15 10v4M19 10v4M7 17v3M17 17v3"/>`,
    display: m`<rect x="3" y="3" width="18" height="14" rx="2"/><path d="M8 21h8M12 17v4M6 7h5v4H6zM14 7h4M14 10h4"/>`,
    storage: m`<path d="M4 6c0-2 3.6-3 8-3s8 1 8 3-3.6 3-8 3-8-1-8-3Z"/><path d="M4 6v6c0 2 3.6 3 8 3s8-1 8-3V6M4 12v6c0 2 3.6 3 8 3s8-1 8-3v-6"/>`,
    startup: m`<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4Z"/>`,
    cleanup: m`<path d="m5 20 7-7"/><path d="m10 11 7-7 4 4-7 7Z"/><path d="m15 6 4 4"/>`,
    files: m`<path d="M4 7h6l2 2h8v11H4Z"/><path d="M4 7V4h7l2 3"/>`,
    windows: m`<rect x="3" y="4" width="18" height="15" rx="2"/><path d="M12 4v15M3 11h18"/><path d="M7 7h2M15 14h2"/>`,
    trash: m`<path d="M5 7h14M8 4h8l1 3M7 7l1 14h8l1-14"/><path d="M10 10v7M14 10v7"/>`,
    sync: m`<path d="M5 8a8 8 0 0 1 14-1"/><path d="m16 3 3 4-5 1M19 16A8 8 0 0 1 5 17"/><path d="m8 21-3-4 5-1"/>`,
    network: m`<circle cx="5" cy="12" r="2"/><circle cx="19" cy="6" r="2"/><circle cx="19" cy="18" r="2"/><path d="m7 11 10-4M7 13l10 4"/>`,
    shield: m`<path d="M12 3 5 6v5c0 5 3 8 7 10 4-2 7-5 7-10V6Z"/><path d="m9 12 2 2 4-5"/>`,
    crash: m`<path d="M6 3h9l4 4v14H6Z"/><path d="M15 3v5h4M9 11l6 6M15 11l-6 6"/>`,
    check: m`<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 6-7"/>`,
    warning: m`<path d="m12 3 10 18H2Z"/><path d="M12 9v5M12 18h.01"/>`,
    error: m`<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>`,
    skipped: m`<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>`,
    backup: m`<path d="M4 8a8 8 0 1 1 1 9"/><path d="M4 4v5h5"/><path d="M12 8v5l3 2"/>`,
    audit: m`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m7 8 1 1 2-3M12 8h5M7 14l1 1 2-3M12 14h5M7 19h10"/>`,
    about: m`<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><circle cx="12" cy="7" r=".8" fill="currentColor"/>`,
    github: m`<path fill="currentColor" stroke="none" d="M10.226 17.284c-2.965-.36-5.054-2.493-5.054-5.256 0-1.123.404-2.336 1.078-3.144-.292-.741-.247-2.314.09-2.965.898-.112 2.111.36 2.83 1.01.853-.269 1.752-.404 2.853-.404 1.1 0 1.999.135 2.807.382.696-.629 1.932-1.1 2.83-.988.315.606.36 2.179.067 2.942.72.854 1.101 2 1.101 3.167 0 2.763-2.089 4.852-5.098 5.234.763.494 1.28 1.572 1.28 2.807v2.336c0 .674.561 1.056 1.235.786 4.066-1.55 7.255-5.615 7.255-10.646C23.5 6.188 18.334 1 11.978 1 5.62 1 .5 6.188.5 12.545c0 4.986 3.167 9.12 7.435 10.669.606.225 1.19-.18 1.19-.786V20.63a2.9 2.9 0 0 1-1.078.224c-1.483 0-2.359-.808-2.987-2.313-.247-.607-.517-.966-1.034-1.033-.27-.023-.359-.135-.359-.27 0-.27.45-.471.898-.471.652 0 1.213.404 1.797 1.235.45.651.921.943 1.483.943.561 0 .92-.202 1.437-.719.382-.381.674-.718.944-.943"/>`,
    star: m`<path fill="currentColor" stroke="none" d="M12 .25a.75.75 0 0 1 .673.418l3.058 6.197 6.839.994a.75.75 0 0 1 .415 1.279l-4.948 4.823 1.168 6.811a.751.751 0 0 1-1.088.791L12 18.347l-6.117 3.216a.75.75 0 0 1-1.088-.79l1.168-6.812-4.948-4.823a.75.75 0 0 1 .416-1.28l6.838-.993L11.328.668A.75.75 0 0 1 12 .25Zm0 2.445L9.44 7.882a.75.75 0 0 1-.565.41l-5.725.832 4.143 4.038a.748.748 0 0 1 .215.664l-.978 5.702 5.121-2.692a.75.75 0 0 1 .698 0l5.12 2.692-.977-5.702a.748.748 0 0 1 .215-.664l4.143-4.038-5.725-.831a.75.75 0 0 1-.565-.41L12 2.694Z"/>`,
    more: m`<circle cx="12" cy="5" r="1" fill="currentColor"/><circle cx="12" cy="12" r="1" fill="currentColor"/><circle cx="12" cy="19" r="1" fill="currentColor"/>`,
    chevronUp: m`<path d="m6 15 6-6 6 6"/>`,
    chevronDown: m`<path d="m6 9 6 6 6-6"/>`,
    close: m`<path d="m6 6 12 12M18 6 6 18"/>`
  };
  return m`<svg viewBox="0 0 24 24" aria-hidden="true">${e[r] || e.about}</svg>`;
}
function Ve(r) {
  let e = [
    r.manifest_display_name,
    r.description,
    r.name
  ].filter(Boolean), t = String(e[0] || "App").replace(/\s+(app|preview|beta)$/i, "").replace(/^(Microsoft|Windows)\s+/i, "").trim(), i = t.split(/[\s._-]+/).filter(Boolean);
  return t.length > 24 && (t = i.slice(0, 3).join(" ")), t || r.name || "App";
}
function Qe(r) {
  return Ve(r).split(/\s+/).filter(Boolean).slice(0, 2).map((e) => e[0]).join("").toUpperCase().slice(0, 2) || "A";
}
function Ce(r) {
  return r.manifest_display_name || r.description ? r.manifest_display_name || r.description : String(r.name || "").split(".").filter((t) => t && !/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(t)).slice(-1)[0] || "Application";
}
function q(r) {
  return r.manifest_publisher_display_name || r.publisher || "Unknown publisher";
}
function Ye(r) {
  let e = q(r);
  return /microsoft/i.test(e) ? v("windows") : e.split(/[\s._-]+/).filter(Boolean).slice(0, 2).map((t) => t[0]).join("").toUpperCase().slice(0, 2) || "?";
}
function Ke(r) {
  let e = ["#0b57d0", "#256d85", "#6d4cc3", "#a34262", "#c06b16", "#2d7d46"], t = 0;
  for (let i of r || "") t = (t << 5) - t + i.charCodeAt(0) | 0;
  return e[Math.abs(t) % e.length];
}
function D(r) {
  let e = Number(r || 0);
  if (!Number.isFinite(e) || e <= 0) return "Not reported";
  let t = ["B", "KB", "MB", "GB", "TB"], i = Math.min(Math.floor(Math.log(e) / Math.log(1024)), t.length - 1);
  return `${(e / 1024 ** i).toFixed(i > 1 ? 1 : 0)} ${t[i]}`;
}
function oe(r, e) {
  let t = r.filter((u) => Number.isFinite(u));
  if (!t.length) return d`<span class="muted">—</span>`;
  let i = 120, a = 30, s = Math.max(...t, 1), l = Math.min(...t, 0), p = Math.max(s - l, 1), h = r.map((u, n) => {
    if (!Number.isFinite(u)) return null;
    let c = r.length === 1 ? i / 2 : n * i / (r.length - 1), o = a - (u - l) / p * (a - 4) - 2;
    return `${c},${o}`;
  }).filter(Boolean).join(" ");
  return d`
    <svg class="sparkline" viewBox="0 0 ${i} ${a}" aria-hidden="true">
      <line x1="0" y1="1" x2="${i}" y2="1"
        stroke="currentColor" stroke-width=".5" opacity=".16"></line>
      <line x1="0" y1="${a / 2}" x2="${i}" y2="${a / 2}"
        stroke="currentColor" stroke-width=".5" opacity=".14"></line>
      <line x1="0" y1="${a - 1}" x2="${i}" y2="${a - 1}"
        stroke="currentColor" stroke-width=".5" opacity=".16"></line>
      <polyline points=${h} fill="none" stroke=${e} stroke-width="2"
        stroke-linecap="round" stroke-linejoin="round"></polyline>
    </svg>
  `;
}
function W(r) {
  if (!r) return "";
  let e = Math.max(
    0,
    Math.floor((Date.now() - new Date(r.checked_at).getTime()) / 1e3)
  ), t = e < 60 ? `${e}s` : `${Math.floor(e / 60)}m`;
  return `${r.cached ? "Cached" : "Fresh"} \xB7 ${t} old`;
}
function H(r, e, t) {
  let i = r.map((a) => a?.[e] == null ? null : Number(a[e])).filter((a) => Number.isFinite(a));
  return i.length ? t === "min" ? Math.min(...i) : t === "max" ? Math.max(...i) : i.reduce((a, s) => a + s, 0) / i.length : null;
}
var ne = class extends _ {
  static properties = {
    page: { type: String },
    data: { type: Object },
    loading: { type: Boolean },
    error: { type: String },
    selected: { type: Object },
    palette: { type: Object },
    status: { type: String },
    updateInfo: { type: Object },
    updateChecking: { type: Boolean },
    updateInstalling: { type: Boolean },
    setupStep: { type: Number },
    setupReview: { type: Object },
    settingsOpen: { type: Boolean },
    themeMode: { type: String },
    accent: { type: String },
    appData: { type: Object },
    appDataLoading: { type: Boolean },
    appVersion: { type: String },
    appPage: { type: Number },
    appPageSize: { type: Number },
    appDetailsLoading: { type: Boolean },
    appLiveLoading: { type: String },
    appSamples: { type: Object },
    appFirewall: { type: Object },
    appUsageDays: { type: Number },
    metricMode: { type: String },
    serviceSamples: { type: Object },
    serviceLiveLoading: { type: String },
    activityLog: { type: Array },
    activityLimit: { type: Number },
    activityOpen: { type: Boolean },
    activityActive: { type: Boolean },
    servicePage: { type: Number },
    servicePageSize: { type: Number },
    inspectorOpen: { type: Boolean },
    inspectorWidth: { type: Number },
    selectedAppName: { type: String },
    editingSetup: { type: Boolean }
  };
  static styles = Q`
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
    :host([data-theme="dark"]) {
      --bg: #111722;
      --surface: #19212e;
      --surface-soft: #222c3a;
      --surface-high: #2a3646;
      --text: #e8edf5;
      --muted: #aeb8c7;
      --danger: #ffb4ab;
      color-scheme: dark;
    }
    :host([data-theme="dark"]) aside { border-color: #2a3544; background: #151d28; }
    :host([data-theme="dark"]) table th { background: #222c3a; }
    :host([data-theme="dark"]) td { border-color: #2d3847; }
    :host([data-theme="dark"]) tbody tr:hover { background: #202b3a; }
    :host([data-theme="dark"]) tbody tr.selected { background: #203657; }
    :host([data-theme="dark"]) .card { box-shadow: 0 1px 0 rgba(0, 0, 0, .3); }
    :host([data-theme="dark"]) button.action:not(.primary) {
      color: #dce5f1; background: #1f2a39; border-color: #43536a;
      box-shadow: 0 1px 2px rgba(0, 0, 0, .22);
    }
    :host([data-theme="dark"]) button.action:not(.primary):hover:not(:disabled) {
      color: #fff; background: #29384b; border-color: color-mix(in srgb, var(--primary) 55%, #7f8da2);
    }
    :host([data-theme="dark"]) button.action:disabled {
      color: #778497; background: #202936; border-color: #2d3847;
    }
    :host([data-theme="dark"]) input, :host([data-theme="dark"]) select {
      color: var(--text); background: #1d2735; border-color: #46556b;
    }
    :host([data-theme="dark"]) .chip {
      color: #c7d1df; background: #273342;
    }
    :host([data-theme="dark"]) .settings-button {
      color: #b9c5d5; background: #1f2a39; border-color: #43536a;
    }
    :host([data-theme="dark"]) .settings-popover,
    :host([data-theme="dark"]) .service-details,
    :host([data-theme="dark"]) .wizard,
    :host([data-theme="dark"]) .palette {
      background: var(--surface);
      box-shadow: 0 18px 48px rgba(0, 0, 0, .42);
    }
    :host([data-theme="dark"]) .update-button {
      color: #ffe4a3; background: #3c3119; border-color: #665126;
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
      display: block; width: 89px; height: 89px; object-fit: contain;
      margin: 0 auto 8px;
      filter: drop-shadow(0 3px 5px rgba(3, 60, 125, .12));
    }
    .brand {
      font-size: 15px; font-weight: 750; margin: 0 10px 6px;
      text-align: center;
    }
    .preview {
      align-self: center; margin: 0 10px 18px; padding: 5px 9px;
      color: var(--accent-text);
      background: linear-gradient(
        120deg,
        var(--primary-soft),
        color-mix(in srgb, var(--primary-soft) 55%, var(--surface))
      );
      border-radius: 6px;
      font-size: 11px; font-weight: 700; letter-spacing: .05em;
    }
    .github-footer {
      display: flex; justify-content: center; gap: 8px;
      margin-top: auto; padding-top: 14px; border-top: 1px solid #e4e8ee;
    }
    .github-footer button {
      width: 34px; height: 34px; display: grid; place-items: center;
      border: 0; border-radius: 9px; color: #596579;
      background: transparent; cursor: pointer;
      transition: color .16s ease, background .16s ease, transform .16s ease;
    }
    .github-footer button:hover {
      color: var(--accent-text); background: var(--primary-soft);
      transform: translateY(-1px);
    }
    .github-footer svg {
      width: 17px; height: 17px; fill: none; stroke: currentColor;
      stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round;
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
    nav button.active {
      color: var(--accent-text);
      background: linear-gradient(
        110deg,
        var(--primary-soft),
        color-mix(in srgb, var(--primary-soft) 72%, var(--surface))
      );
    }
    nav svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
    main {
      min-width: 0; min-height: 0; height: 100vh; overflow: hidden;
      padding: 32px 32px 0; display: flex; flex-direction: column;
    }
    header { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; }
    .header-actions { position: relative; display: flex; align-items: center; gap: 8px; }
    .settings-button {
      width: 36px; height: 36px; border: 1px solid #cfd7e3; border-radius: 9px;
      display: grid; place-items: center; color: var(--muted); background: var(--surface);
      cursor: pointer; box-shadow: 0 1px 2px rgba(24, 34, 48, .05);
    }
    .settings-button svg {
      width: 18px; height: 18px; fill: none; stroke: currentColor;
      stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round;
    }
    .settings-popover {
      position: absolute; right: 0; top: 44px; z-index: 30; width: 250px;
      padding: 16px; border-radius: 12px; color: var(--text); background: var(--surface);
      box-shadow: 0 16px 42px rgba(24, 34, 48, .2);
    }
    .settings-popover h3 { margin: 0 0 12px; font-size: 14px; }
    .settings-popover fieldset { border: 0; padding: 0; margin: 0 0 14px; }
    .settings-popover legend {
      margin-bottom: 7px; color: var(--muted); font-size: 11px; font-weight: 700;
      text-transform: uppercase; letter-spacing: .05em;
    }
    .theme-options, .accent-options { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
    .theme-options button {
      min-height: 34px; border: 1px solid #cfd7e3; border-radius: 7px;
      color: var(--text); background: var(--surface); cursor: pointer;
    }
    .theme-options button.active {
      color: var(--accent-text); border-color: var(--primary); background: var(--primary-soft);
    }
    .accent-options button {
      width: 34px; height: 34px; border-radius: 50%; border: 2px solid transparent;
      cursor: pointer; box-shadow: inset 0 0 0 3px var(--surface);
    }
    .accent-options button.active { border-color: var(--text); }
    h1 { margin: 0; font-size: 28px; letter-spacing: -.025em; }
    .description, .lede { color: var(--muted); line-height: 1.55; }
    .description { margin-top: 6px; }
    .terminal {
      flex: 0 0 auto; margin: 0 -32px; overflow: hidden;
      color: #dce5f1; background: #101722;
      border-top: 1px solid #29374a;
      box-shadow: 0 -6px 18px rgba(0, 0, 0, .08);
    }
    .terminal.collapsed { height: 42px; }
    .terminal-header {
      min-height: 42px; display: flex; align-items: center; gap: 10px;
      padding: 0 18px; border-bottom: 1px solid #29374a;
      font-size: 11px; color: #9fb0c5; cursor: pointer;
    }
    .terminal-title {
      flex: 0 0 auto; font-weight: 700; letter-spacing: .04em;
      text-transform: uppercase;
    }
    .terminal-message {
      flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis;
      white-space: nowrap; color: #c7d2e2; font-size: 12px;
    }
    .terminal-message.error { color: #fda4af; }
    .terminal-count {
      min-width: 20px; padding: 2px 6px; border-radius: 999px;
      color: #dce5f1; background: #29374a; text-align: center;
      font-size: 10px; font-weight: 700;
    }
    .terminal-dot {
      width: 7px; height: 7px; border-radius: 50%; background: #64748b;
      opacity: .28; transition: opacity .25s ease, background .25s ease;
    }
    .terminal-dot.success { background: #34d399; opacity: 1; }
    .terminal-dot.error { background: #fb7185; opacity: 1; }
    .terminal-dot.inactive { opacity: .18; }
    .terminal-header button {
      min-height: 26px; padding: 3px 8px; border: 1px solid #3a4b61;
      border-radius: 6px; color: #c7d2e2; background: #182230; cursor: pointer;
    }
    .terminal-body {
      height: 160px; overflow: auto; padding: 9px 18px 12px;
      font-family: "Cascadia Code", Consolas, monospace; font-size: 11px;
      line-height: 1.55;
    }
    .terminal.collapsed .terminal-body { display: none; }
    .terminal-toggle {
      width: 28px; height: 28px; padding: 5px !important;
      display: grid !important; place-items: center;
      border: 0 !important; background: transparent !important;
    }
    .terminal-toggle svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.8; }
    .terminal-row { display: grid; grid-template-columns: 82px 58px 1fr; gap: 9px; padding: 2px 0; }
    .terminal-row time { color: #718096; }
    .terminal-row .info { color: #93c5fd; }
    .terminal-row .success { color: #6ee7b7; }
    .terminal-row .error { color: #fda4af; }
    .section { margin-top: 28px; padding-bottom: 16px; min-height: 0; flex: 1; overflow: auto; }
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
      color: #fff;
      background: linear-gradient(
        180deg,
        color-mix(in srgb, var(--primary) 92%, white),
        var(--primary-hover)
      );
      border-color: var(--primary);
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
    .overview-grid, .cleanup-grid, .app-grid, .visual-grid {
      display: grid; gap: 16px; max-width: 1440px;
    }
    .overview-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }
    .cleanup-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .app-grid { grid-template-columns: 1fr; }
    .pagination {
      display: flex; align-items: center; justify-content: center; gap: 8px;
      margin: 18px 0 0; padding-top: 12px; border-top: 1px solid #e4e8ee;
    }
    .app-store-grid {
      display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px; max-width: 1440px;
    }
    .content-inspector .app-store-grid {
      grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr));
    }
    .app-card {
      min-height: 220px; max-width: 430px; display: flex; flex-direction: column;
      cursor: pointer; position: relative;
    }
    .app-card.selected {
      border-top-color: var(--primary);
      box-shadow: 0 7px 20px color-mix(in srgb, var(--primary) 14%, transparent);
    }
    .app-card:focus-visible { outline: 3px solid color-mix(in srgb, var(--primary) 35%, transparent); outline-offset: 2px; }
    .app-identity { display: flex; gap: 12px; align-items: center; }
    .app-icon {
      width: 54px; height: 54px; border-radius: 13px; flex: 0 0 54px;
      display: grid; place-items: center; overflow: hidden;
      color: #fff; font-weight: 750; font-size: 17px;
      background: linear-gradient(145deg, var(--app-color), color-mix(in srgb, var(--app-color) 72%, #0b1a2d));
      box-shadow: 0 5px 14px color-mix(in srgb, var(--app-color) 25%, transparent);
    }
    .app-icon img { width: 100%; height: 100%; object-fit: contain; background: #fff; }
    .app-name { min-width: 0; }
    .app-name h3 {
      margin-bottom: 3px; display: -webkit-box; -webkit-line-clamp: 2;
      -webkit-box-orient: vertical; overflow: hidden; line-height: 1.25;
      overflow-wrap: anywhere;
    }
    .app-name small { color: var(--muted); display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .app-card .app-summary {
      margin: 13px 0 8px; color: var(--muted); font-size: 12px; line-height: 1.45;
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
    }
    .app-card .app-stats { display: flex; gap: 8px; color: var(--muted); font-size: 11px; }
    .app-card .toolbar { margin: 14px 0 0; margin-top: auto; }
    .app-card .chip { align-self: flex-start; margin-top: 12px; }
    .new-indicator {
      position: absolute; right: 14px; top: 14px; width: 9px; height: 9px;
      border-radius: 50%; background: #dc2626; box-shadow: 0 0 0 3px color-mix(in srgb, #dc2626 14%, transparent);
    }
    .publisher-mark {
      width: 20px; height: 20px; flex: 0 0 20px; border-radius: 6px;
      display: inline-grid; place-items: center; color: var(--accent-text);
      background: var(--primary-soft); font-size: 8px; font-weight: 800;
    }
    .publisher-mark svg { width: 13px; height: 13px; fill: none; stroke: currentColor; stroke-width: 1.7; }
    .app-publisher { display: flex; align-items: center; gap: 6px; min-width: 0; }
    .app-actions {
      display: grid; grid-template-columns: repeat(5, 34px);
      justify-content: end; gap: 6px; margin-top: auto; padding-top: 12px;
    }
    .app-actions .icon-action { margin: 0; }
    .spark-grid {
      display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px; margin: 10px 0 2px;
    }
    .spark-grid div {
      min-width: 0; padding: 7px; border-radius: 7px; background: var(--surface-soft);
    }
    .spark-grid strong {
      display: block; margin-bottom: 3px; color: var(--muted);
      font-size: 10px; font-weight: 650;
    }
    .sparkline { display: block; width: 100%; height: 30px; }
    .live-sample {
      color: var(--muted); font-size: 11px; margin-top: 6px;
    }
    .visual-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .power-plan { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; }
    .power-plan select { min-width: 280px; }
    .power-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
    .power-card .power-inputs {
      display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 14px 0;
    }
    .power-card label { color: var(--muted); font-size: 11px; font-weight: 600; }
    .power-card input {
      width: 100%; min-height: 36px; margin-top: 5px;
      border: 1px solid #cfd7e3; border-radius: 8px; padding: 7px 10px;
      color: var(--text); background: var(--surface);
    }
    .card {
      background: var(--surface); border-radius: 12px; padding: 20px;
      box-shadow: 0 1px 0 rgba(24, 34, 48, .05);
      border-top: 2px solid transparent;
      transition: box-shadow .18s ease, transform .18s ease;
    }
    .card:hover {
      border-top-color: color-mix(in srgb, var(--primary) 48%, transparent);
      background: linear-gradient(
        180deg,
        var(--surface),
        color-mix(in srgb, var(--surface) 96%, var(--primary-soft))
      );
      box-shadow: 0 7px 20px rgba(24, 34, 48, .08); transform: translateY(-1px);
    }
    .card h3 { margin: 0 0 7px; font-size: 15px; }
    .card p { margin: 0; color: var(--muted); line-height: 1.5; }
    .card button { margin-top: 16px; }
    .overview-card {
      min-height: 166px; padding: 16px; display: flex; flex-direction: column;
      cursor: pointer;
    }
    .overview-card .overview-icon {
      width: 30px; height: 30px; display: grid; place-items: center;
      margin-bottom: 11px; color: var(--accent-text); border-radius: 8px;
      background: linear-gradient(
        145deg,
        var(--primary-soft),
        color-mix(in srgb, var(--primary-soft) 65%, var(--surface))
      );
    }
    .overview-card .overview-icon svg {
      width: 18px; height: 18px; fill: none; stroke: currentColor;
      stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round;
    }
    .overview-card h3 { margin-bottom: 5px; font-size: 14px; }
    .overview-card p { font-size: 12px; line-height: 1.42; }
    .overview-card .overview-summary { color: #344054; font-weight: 600; margin-bottom: 3px; }
    .overview-card:focus-visible { outline: 3px solid color-mix(in srgb, var(--primary) 35%, transparent); outline-offset: 2px; }
    .row-actions { display: inline-flex; gap: 6px; }
    .row-actions .action { min-width: 78px; padding-inline: 10px; }
    .icon-action {
      width: 34px; min-width: 34px !important; height: 34px;
      min-height: 34px !important; padding: 7px !important;
      display: inline-grid; place-items: center;
    }
    .icon-action svg {
      width: 17px; height: 17px; fill: none; stroke: currentColor;
      stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round;
    }
    .cleanup-card { padding: 15px; display: flex; flex-direction: column; min-height: 190px; }
    .cleanup-card {
      position: relative; height: 190px; min-height: 190px; overflow: visible;
    }
    .cleanup-card.unavailable { background: var(--surface-soft); color: var(--muted); box-shadow: none; }
    .cleanup-card .icon { width: 28px; height: 28px; color: var(--accent-text); margin-bottom: 9px; }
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
    .list-controls { display: flex; align-items: center; gap: 8px; margin-bottom: 14px; }
    .list-controls input, .list-controls select {
      min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px;
      padding: 7px 10px; color: var(--text); background: var(--surface);
    }
    .list-controls input { min-width: 260px; }
    .list-controls .count { color: var(--muted); font-size: 12px; }
    .services-table th:first-child, .services-table td:first-child {
      width: 42px; text-align: center;
    }
    .services-table tbody tr { cursor: pointer; }
    .service-details {
      margin: 0; padding: 16px 18px 20px; border-radius: 10px 0 0 10px;
      background: var(--surface);
    }
    .service-details h3 { margin: 0 0 7px; font-size: 15px; color: var(--accent-text); }
    .service-detail-header {
      display: flex; align-items: center; justify-content: space-between; gap: 16px;
    }
    .service-detail-header p { margin: 3px 0 0; }
    .service-detail-heading { min-width: 0; }
    .compact-action { min-height: 30px; padding: 5px 10px; font-size: 12px; }
    .service-details p { margin: 5px 0 0; color: var(--muted); line-height: 1.5; }
    .service-detail-grid {
      display: grid; grid-template-columns: 1fr;
      gap: 10px 16px; margin-top: 12px;
    }
    .service-detail-grid span { color: var(--muted); font-size: 11px; }
    .service-detail-grid strong { display: block; margin-top: 3px; font-size: 12px; }
    .content-inspector {
      width: 100%; min-width: 0; display: grid;
      grid-template-columns: minmax(260px, var(--inspector-width)) 6px minmax(0, 1fr);
      align-items: stretch;
    }
    .content-inspector.collapsed { grid-template-columns: 0 0 minmax(0, 1fr); }
    .content-inspector.collapsed .inspector-panel { display: none; }
    .content-inspector.collapsed .inspector-divider { display: none; }
    .inspector-panel {
      min-width: 0; border: 1px solid #e2e8f0; border-right: 0;
      border-radius: 10px 0 0 10px; background: var(--surface);
    }
    .inspector-panel-header {
      min-height: 42px; display: flex; align-items: center; justify-content: space-between;
      gap: 8px; padding: 9px 12px; border-bottom: 1px solid #e2e8f0;
      color: var(--muted); font-size: 11px; font-weight: 700; letter-spacing: .04em;
      text-transform: uppercase;
    }
    .inspector-panel-header button { border: 0; background: transparent; color: var(--muted); cursor: pointer; }
    .inspector-divider {
      width: 6px; cursor: col-resize; touch-action: none; background: var(--surface-soft);
      border-block: 1px solid #e2e8f0;
    }
    .inspector-divider::after {
      content: ""; display: block; width: 2px; height: 38px; margin: 12px 2px;
      border-radius: 999px; background: #c7d0dd;
    }
    .inspector-divider:focus-visible { outline: 2px solid var(--primary); outline-offset: -2px; }
    .inspector-content { overflow: auto; min-width: 0; }
    .app-detail-block { margin-top: 16px; }
    .app-detail-block dt { color: var(--muted); font-size: 11px; }
    .app-detail-block dd { margin: 3px 0 12px; overflow-wrap: anywhere; font-size: 12px; line-height: 1.45; }
    .inspector-reopen {
      position: absolute; left: 0; top: 8px; z-index: 3;
      writing-mode: vertical-rl; transform: rotate(180deg);
      min-height: 36px; border-radius: 8px 0 0 8px;
    }
    .registry-table { table-layout: fixed; }
    .registry-table th:nth-child(1), .registry-table td:nth-child(1) { width: 56px; text-align: center; }
    .registry-table th:nth-child(2), .registry-table td:nth-child(2) { width: 21%; }
    .registry-table th:nth-child(3), .registry-table td:nth-child(3) { width: 17%; }
    .registry-table th:nth-child(4), .registry-table td:nth-child(4) { width: 17%; }
    .registry-table th:nth-child(5), .registry-table td:nth-child(5) { width: 28%; }
    .registry-table th:nth-child(6), .registry-table td:nth-child(6) { width: 112px; text-align: center; }
    .registry-table td, .registry-table th {
      overflow: hidden; text-overflow: ellipsis;
    }
    .registry-table select { display: block; max-width: 180px; margin-top: 6px; }
    .registry-state-actions { display: flex; align-items: center; justify-content: flex-end; gap: 7px; }
    .refresh-row:hover svg, .refresh-row:focus-visible svg { animation: spin .65s linear infinite; }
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
      position: relative;
      color: #6b4f00; background: #fef3d0; border-color: #efd99b;
    }
    .update-button::before {
      content: ""; position: absolute; right: -3px; top: -4px; z-index: 1;
      width: 8px; height: 8px; border-radius: 50%;
      border: 2px solid var(--surface);
      background: #d93025; box-shadow: 0 0 0 0 rgba(217, 48, 37, .42);
      animation: update-pulse 1.8s ease-out infinite;
    }
    .button-busy {
      position: relative; min-width: 112px; pointer-events: none;
    }
    .button-busy::after {
      content: ""; display: inline-block; width: 12px; height: 12px;
      margin-left: 7px; vertical-align: -2px; border-radius: 50%;
      border: 2px solid color-mix(in srgb, currentColor 35%, transparent);
      border-top-color: currentColor; animation: spin .75s linear infinite;
    }
    @keyframes update-pulse {
      0% { box-shadow: 0 0 0 0 rgba(217, 48, 37, .42); }
      70% { box-shadow: 0 0 0 7px rgba(217, 48, 37, 0); }
      100% { box-shadow: 0 0 0 0 rgba(217, 48, 37, 0); }
    }
    table { width: 100%; border-collapse: separate; border-spacing: 0; overflow: hidden; border-radius: 10px; background: var(--surface); }
    th { padding: 10px 12px; text-align: left; color: var(--muted); background: var(--surface-soft); font-size: 12px; font-weight: 650; }
    th { border-bottom: 2px solid color-mix(in srgb, var(--primary) 28%, transparent); }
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
    .wizard {
      max-width: 760px; margin: 0 auto; padding: 26px;
      background: var(--surface); border-radius: 14px;
      box-shadow: 0 8px 28px rgba(24, 34, 48, .08);
    }
    .wizard-progress {
      display: grid; grid-template-columns: repeat(7, 1fr);
      gap: 5px; margin-bottom: 22px;
    }
    .wizard-progress span { height: 4px; border-radius: 999px; background: #dfe5ed; }
    .wizard-progress span.complete {
      background: linear-gradient(90deg, var(--primary-hover), var(--primary));
    }
    .wizard-step { color: var(--accent-text); font-size: 12px; font-weight: 650; }
    .wizard h2 { margin: 8px 0; font-size: 23px; letter-spacing: -.02em; }
    .wizard > p { color: var(--muted); line-height: 1.6; max-width: 620px; }
    .wizard-choices {
      display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px; margin: 22px 0;
    }
    .wizard-choice {
      min-height: 92px; border: 1px solid #cfd7e3; border-radius: 10px;
      padding: 16px; text-align: left; color: var(--text); background: var(--surface);
      cursor: pointer;
      transition: border-color .16s ease, background .16s ease, box-shadow .16s ease;
    }
    .wizard-choice:hover {
      border-color: #92b4ec; box-shadow: 0 4px 14px rgba(24, 34, 48, .08);
    }
    .wizard-choice.active {
      border-color: var(--primary); background: var(--primary-soft); color: var(--accent-text);
    }
    .wizard-actions {
      display: flex; justify-content: space-between; align-items: center;
      margin-top: 22px;
    }
    .wizard-review { margin-top: 18px; display: grid; gap: 8px; }
    .wizard-review div {
      padding: 10px 12px; border-radius: 8px; background: var(--surface-soft);
    }
    .setup-complete { max-width: 1100px; }
    .setup-complete-header {
      display: flex; align-items: flex-start; justify-content: space-between; gap: 18px;
      margin-bottom: 22px;
    }
    .complete-mark {
      display: inline-flex; align-items: center; gap: 8px; color: #137333;
      font-weight: 700; font-size: 13px;
    }
    .complete-mark svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.8; }
    .device-map {
      display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px;
      position: relative; margin: 22px 0; padding-top: 42px;
    }
    .device-map::before {
      content: ""; position: absolute; top: 20px; left: 12%; right: 12%;
      border-top: 2px solid color-mix(in srgb, var(--primary) 32%, #dfe5ed);
    }
    .device-node {
      min-width: 0; padding: 18px 16px; border-radius: 12px;
      background: var(--surface-soft); border: 1px solid #dfe5ed; position: relative;
    }
    .device-node::before {
      content: ""; position: absolute; top: -23px; left: 50%; height: 22px;
      border-left: 2px solid color-mix(in srgb, var(--primary) 32%, #dfe5ed);
    }
    .device-node-icon { width: 36px; height: 36px; margin-bottom: 12px; color: var(--accent-text); }
    .device-node-icon svg { width: 100%; height: 100%; fill: none; stroke: currentColor; stroke-width: 1.6; }
    .device-node h3 { margin-bottom: 5px; font-size: 13px; }
    .device-node p { font-size: 12px; overflow-wrap: anywhere; }
    .device-detail-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
    .device-detail-list div { padding: 10px 12px; border-radius: 8px; background: var(--surface-soft); }
    .device-detail-list span { display: block; color: var(--muted); font-size: 11px; }
    .device-detail-list strong { display: block; margin-top: 3px; font-size: 12px; overflow-wrap: anywhere; }
    .palette-layer { position: fixed; inset: 0; z-index: 20; display: flex; justify-content: center; align-items: flex-start; padding-top: 64px; background: rgba(32, 33, 36, .04); }
    .palette {
      width: min(760px, calc(100vw - 80px)); max-height: calc(100vh - 130px);
      display: flex; flex-direction: column; padding: 20px; background: var(--surface);
      border-radius: 14px;
      border-top: 3px solid color-mix(in srgb, var(--primary) 48%, transparent);
      box-shadow: 0 22px 65px rgba(24, 34, 48, .25), 0 3px 12px rgba(24, 34, 48, .12);
    }
    .palette header { align-items: center; }
    .palette h2 { margin: 0; font-size: 17px; }
    .palette-content { margin: 14px 0; max-height: 45vh; overflow: auto; color: var(--muted); white-space: pre-wrap; line-height: 1.55; font-family: "Cascadia Code", Consolas, monospace; font-size: 12px; }
    .palette .actions { display: flex; gap: 8px; justify-content: flex-end; }
    kbd { color: var(--muted); background: var(--surface-soft); border-radius: 4px; padding: 3px 6px; font-size: 11px; }
    @media (max-width: 1050px) {
      .cleanup-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .overview-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .power-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .app-store-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .device-map { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 820px) {
      .shell { grid-template-columns: 210px minmax(0, 1fr); }
      main { padding: 24px 20px; }
      .cleanup-grid, .overview-grid, .power-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .content-inspector { grid-template-columns: minmax(240px, 42%) 6px minmax(0, 1fr); }
      .device-map, .device-detail-list { grid-template-columns: 1fr; }
    }
  `;
  constructor() {
    super(), this.page = "Overview", this.data = null, this.loading = !0, this.error = "", this.status = "", this.selected = /* @__PURE__ */ new Set(), this.bulkOption = "", this.serviceQuery = localStorage.getItem("wt-filter-serviceQuery") || "", this.serviceState = localStorage.getItem("wt-filter-serviceState") || "", this.serviceSearchField = localStorage.getItem("wt-filter-serviceSearchField") || "name", this.selectedServiceName = "", this.registryQuery = localStorage.getItem("wt-filter-registryQuery") || "", this.registryStatus = localStorage.getItem("wt-filter-registryStatus") || "", this.registrySearchField = localStorage.getItem("wt-filter-registrySearchField") || "name", this.appQuery = localStorage.getItem("wt-filter-appQuery") || "", this.appCategory = localStorage.getItem("wt-filter-appCategory") || "", this.appSearchField = localStorage.getItem("wt-filter-appSearchField") || "name", this.appData = null, this.appDataLoading = !1, this.appPage = 1, this.appPageSize = 12, this.appDetailsLoading = !1, this.appLiveLoading = "", this.appSamples = /* @__PURE__ */ new Map(), this.serviceSamples = /* @__PURE__ */ new Map(), this.serviceLiveLoading = "", this.servicePage = 1, this.servicePageSize = 20, this.inspectorOpen = !0, this.inspectorWidth = Number.parseInt(
      localStorage.getItem("wt-inspector-width") || "320",
      10
    ), this.selectedAppName = "", this.editingSetup = !1, this.activityLimit = Number.parseInt(
      localStorage.getItem("wt-activity-limit") || "100",
      10
    ), this.activityOpen = !1, this.activityActive = !1, this.activityTimer = 0;
    try {
      this.activityLog = JSON.parse(
        localStorage.getItem("wt-activity-log") || "[]"
      );
    } catch {
      this.activityLog = [];
    }
    this.appFirewall = /* @__PURE__ */ new Map(), this.appUsageDays = Number.parseInt(localStorage.getItem("wt-app-usage-days") || "7", 10), this.metricMode = localStorage.getItem("wt-metric-mode") || "avg", this.updateInfo = null, this.updateChecking = !1, this.updateInstalling = !1, this.palette = null, this.setupStep = 0, this.setupReview = null, this.settingsOpen = !1, this.themeMode = localStorage.getItem("wt-theme") || "system", this.accent = localStorage.getItem("wt-accent") || "blue", this.systemTheme = window.matchMedia("(prefers-color-scheme: dark)"), this.appVersion = "", this.loadSequence = 0, this.systemThemeChanged = () => {
      this.themeMode === "system" && this.applyAppearance();
    }, this.handleKey = (e) => {
      this.palette && (e.key === "Escape" && this.cancelPalette(), e.key === "Enter" && this.confirmPalette());
    };
  }
  connectedCallback() {
    super.connectedCallback(), this.applyAppearance(), this.systemTheme.addEventListener?.("change", this.systemThemeChanged), window.addEventListener("keydown", this.handleKey);
    let e = () => {
      this.load(this.page), window.pywebview.api.app_version().then((i) => {
        this.appVersion = i;
      }).catch(() => {
      });
    };
    window.pywebview?.api ? e() : window.addEventListener("pywebviewready", e, { once: !0 }), window.pywebview?.api ? this.checkForUpdates() : window.addEventListener("pywebviewready", () => this.checkForUpdates(), { once: !0 });
  }
  disconnectedCallback() {
    window.clearTimeout(this.activityTimer), window.removeEventListener("keydown", this.handleKey), this.systemTheme.removeEventListener?.("change", this.systemThemeChanged), super.disconnectedCallback();
  }
  updated(e) {
    if (e.has("status") || e.has("error")) {
      let t = this.error || this.status;
      if (t && t !== this.lastActivityMessage) {
        this.lastActivityMessage = t;
        let i = this.error ? "error" : /complete|completed|saved|updated|up to date|refreshed|loaded/i.test(t) ? "success" : "info";
        this.recordActivity(t, i);
      }
    }
  }
  recordActivity(e, t) {
    let i = {
      at: (/* @__PURE__ */ new Date()).toISOString(),
      level: t,
      message: e
    };
    this.activityLog = [...this.activityLog, i].slice(-this.activityLimit), localStorage.setItem("wt-activity-log", JSON.stringify(this.activityLog)), this.activityActive = !0, window.clearTimeout(this.activityTimer), this.activityTimer = window.setTimeout(() => {
      this.activityActive = !1;
    }, 1800);
  }
  setActivityLimit(e) {
    this.activityLimit = e, localStorage.setItem("wt-activity-limit", String(e)), this.activityLog = this.activityLog.slice(-e), localStorage.setItem("wt-activity-log", JSON.stringify(this.activityLog));
  }
  showActivity() {
    this.activityOpen = !this.activityOpen;
  }
  toggleInspector() {
    this.inspectorOpen = !this.inspectorOpen;
  }
  startInspectorResize(e) {
    e.preventDefault();
    let t = e.clientX, i = this.inspectorWidth, a = (l) => {
      this.inspectorWidth = Math.max(260, Math.min(560, i + l.clientX - t)), localStorage.setItem("wt-inspector-width", String(this.inspectorWidth));
    }, s = () => {
      window.removeEventListener("pointermove", a), window.removeEventListener("pointerup", s);
    };
    window.addEventListener("pointermove", a), window.addEventListener("pointerup", s);
  }
  resizeInspectorWithKeyboard(e) {
    ["ArrowLeft", "ArrowRight"].includes(e.key) && (e.preventDefault(), this.inspectorWidth = Math.max(
      260,
      Math.min(560, this.inspectorWidth + (e.key === "ArrowRight" ? 16 : -16))
    ), localStorage.setItem("wt-inspector-width", String(this.inspectorWidth)));
  }
  clearActivity() {
    this.activityLog = [], localStorage.setItem("wt-activity-log", "[]");
  }
  clearSavedFilters() {
    for (let e of [
      "serviceQuery",
      "serviceState",
      "serviceSearchField",
      "registryQuery",
      "registryStatus",
      "registrySearchField",
      "appQuery",
      "appCategory",
      "appSearchField"
    ])
      localStorage.removeItem(`wt-filter-${e}`);
    this.serviceQuery = "", this.serviceState = "", this.serviceSearchField = "name", this.registryQuery = "", this.registryStatus = "", this.registrySearchField = "name", this.appQuery = "", this.appCategory = "", this.appSearchField = "name", this.status = "Saved list filters were reset.", this.requestUpdate();
  }
  applyAppearance() {
    let e = this.themeMode === "dark" || this.themeMode === "system" && this.systemTheme.matches;
    this.setAttribute("data-theme", e ? "dark" : "light");
    let t = {
      blue: ["#0b57d0", "#0849af", "#dce8ff", "#193a68", "#8ab4f8"],
      indigo: ["#5b5bd6", "#4646b8", "#e8e8ff", "#34346f", "#b8b7ff"],
      teal: ["#087f8c", "#066772", "#dcf5f7", "#17464d", "#7bd5dc"]
    }, [i, a, s, l, p] = t[this.accent] || t.blue;
    this.style.setProperty("--primary", i), this.style.setProperty("--primary-hover", a), this.style.setProperty("--primary-soft", e ? l : s), this.style.setProperty("--accent-text", e ? p : i);
  }
  setTheme(e) {
    this.themeMode = e, localStorage.setItem("wt-theme", e), this.settingsOpen = !1, this.applyAppearance();
  }
  setAccent(e) {
    this.accent = e, localStorage.setItem("wt-accent", e), this.settingsOpen = !1, this.applyAppearance();
  }
  setListFilter(e, t) {
    this[e] = t, localStorage.setItem(`wt-filter-${e}`, t), e.startsWith("app") && (this.appPage = 1, queueMicrotask(() => this.ensureAppPageDetails())), e.startsWith("service") && (this.servicePage = 1), this.requestUpdate();
  }
  async load(e) {
    let t = ++this.loadSequence;
    this.page = e, this.loading = !0, this.error = "", this.status = `Loading ${e}...`, this.selected = /* @__PURE__ */ new Set(), this.bulkOption = "", e === "Cleanup" && (this.appData = null), e === "Setup" && (this.setupStep = 0, this.setupReview = null, this.editingSetup = !1);
    try {
      if (this.data = await window.pywebview.api.load_page(e), t !== this.loadSequence || this.page !== e) return;
      this.status = `Loaded ${e}.`, e === "Apps" && this.ensureAppPageDetails(), e === "Services" && !this.selectedServiceName && this.data?.items?.length && (this.selectedServiceName = this.data.items[0].name);
    } catch (i) {
      if (t !== this.loadSequence || this.page !== e) return;
      this.error = String(i), this.status = `${e} failed.`;
    } finally {
      this.loading = !1;
    }
  }
  async refresh(e) {
    let t = ++this.loadSequence;
    this.page = e, this.loading = !0, this.error = "", this.status = `Refreshing ${e}...`;
    try {
      if (this.data = await window.pywebview.api.refresh_page(e), t !== this.loadSequence || this.page !== e) return;
      this.status = `Refreshed ${e}.`, e === "Apps" && this.ensureAppPageDetails();
    } catch (i) {
      if (t !== this.loadSequence || this.page !== e) return;
      this.error = String(i), this.status = `${e} refresh failed.`;
    } finally {
      t === this.loadSequence && (this.loading = !1);
    }
  }
  async loadAppDetails(e) {
    let t = e.map((i) => i.name);
    if (!(!t.length || this.appDetailsLoading)) {
      this.appDetailsLoading = !0;
      try {
        let i = await window.pywebview.api.app_details(t), a = new Map(
          (i.packages || []).map((s) => [s.name.toLowerCase(), s])
        );
        this.data.packages = (this.data.packages || []).map(
          (s) => a.has(s.name.toLowerCase()) ? { ...s, ...a.get(s.name.toLowerCase()) } : s
        ), await this.loadAppHistories(t), this.requestUpdate();
      } catch (i) {
        this.error = String(i);
      } finally {
        this.appDetailsLoading = !1;
      }
    }
  }
  async loadAppHistories(e) {
    if (!e.length) return;
    let t = await window.pywebview.api.app_live_histories(
      e,
      this.appUsageDays
    );
    for (let i of e) {
      let a = t.samples?.[i] || [];
      a.length && this.appSamples.set(i, a);
    }
    this.appSamples = new Map(this.appSamples);
  }
  async setAppUsageDays(e) {
    this.appUsageDays = e, localStorage.setItem("wt-app-usage-days", String(e));
    let t = this.data?.packages || [];
    await this.loadAppHistories(t.slice(
      (this.appPage - 1) * this.appPageSize,
      this.appPage * this.appPageSize
    ).map((i) => i.name)), this.requestUpdate();
  }
  setMetricMode(e) {
    this.metricMode = e, localStorage.setItem("wt-metric-mode", e), this.requestUpdate();
  }
  async sampleAppUsage(e) {
    if (!this.appLiveLoading) {
      this.appLiveLoading = e.name;
      try {
        let t = await window.pywebview.api.app_live(e.name), i = this.appSamples.get(e.name) || [];
        this.appSamples.set(e.name, [...i, t].slice(-20)), this.appSamples = new Map(this.appSamples), this.status = `${e.manifest_display_name || e.name}: sampled at ${new Date(t.sampled_at).toLocaleTimeString()}.`;
      } catch (t) {
        this.error = String(t), this.status = "Live sample failed.";
      } finally {
        this.appLiveLoading = "";
      }
    }
  }
  async sampleServiceUsage(e) {
    if (!this.serviceLiveLoading) {
      this.serviceLiveLoading = e.name;
      try {
        let t = await window.pywebview.api.service_live(e.name), i = this.serviceSamples.get(e.name) || [];
        this.serviceSamples.set(e.name, [...i, t].slice(-20)), this.serviceSamples = new Map(this.serviceSamples);
      } catch {
        this.error = "", this.status = "CPU/memory sample is not currently available for this service.";
      } finally {
        this.serviceLiveLoading = "";
      }
    }
  }
  async showAppNetwork(e) {
    try {
      let t = this.appFirewall.get(e.name);
      t || (t = await window.pywebview.api.app_firewall(e.name), this.appFirewall.set(e.name, t));
      let i = !t.blocked;
      this.openPalette(
        `${i ? "Block" : "Allow"} outbound network access`,
        [
          e.manifest_display_name || e.name,
          "",
          `Current state: ${t.blocked ? "Blocked by Windows Tweaks" : "Not blocked by Windows Tweaks"}`,
          `Executables: ${(t.executables || []).join(", ") || "None reported"}`,
          `Existing rules: ${(t.rules || []).length}`,
          "",
          i ? "This creates reversible outbound-block firewall rules for the packaged executables." : "This removes only the outbound-block rules created by Windows Tweaks for this package."
        ].join(`
`),
        "app_firewall",
        { name: e.name, blocked: i }
      );
    } catch {
      this.error = "", this.status = "Firewall details are temporarily unavailable for this package.";
    }
  }
  ensureAppPageDetails() {
    let e = this.data?.packages || [], t = (this.appPage - 1) * this.appPageSize, i = e.slice(t, t + this.appPageSize);
    this.loadAppDetails(
      i.filter(
        (a) => !a.manifest_display_name && !a.manifest_logo_base64 && !a.install_size_bytes
      )
    );
  }
  async perform(e, t = {}) {
    e === "update" && (this.updateInstalling = !0);
    try {
      this.loading = !0, this.error = "";
      let i = await window.pywebview.api.perform(e, t);
      return this.status = i.message || "Operation complete.", e === "app_firewall" && (this.appFirewall.delete(t.name), this.appFirewall = new Map(this.appFirewall)), e === "save_setup" && (this.editingSetup = !1), i.update_not_needed && (this.updateInfo = null), i.restart_required ? (this.status = "Update is running in the background. The GUI will close and restart shortly.", window.setTimeout(async () => {
        try {
          await window.pywebview.api.restart();
        } catch {
          this.error = "", this.status = "Update completed, but the automatic restart could not be started. Reopen Windows Tweaks manually.";
        }
      }, 600), i) : (await this.load(this.page), i);
    } catch (i) {
      return e === "update" ? (this.error = "", this.status = "Update could not start automatically. Your current installation was left unchanged.") : (this.error = String(i), this.status = "Operation failed."), null;
    } finally {
      this.loading = !1, e === "update" && (this.updateInstalling = !1);
    }
  }
  async checkForUpdates(e = !1) {
    if (!(this.updateChecking || this.updateInstalling)) {
      if (this.updateChecking = !0, !e)
        try {
          let t = await window.pywebview.api.update_result();
          t && (this.error = "", this.status = t.error ? "Update did not finish. Your current installation is still available; try again later." : t.message || "Update completed.");
        } catch {
          this.error = "";
        }
      try {
        let t = e ? await window.pywebview.api.check_update() : await window.pywebview.api.update_notice(), i = t?.relationship || (t?.revisions_differ ? "behind" : "equal");
        if (this.updateInfo = i === "behind" ? t : null, e) {
          let a = t?.checkout || "unknown checkout", s = (t?.current_commit || "").slice(0, 8), l = (t?.remote_commit || "").slice(0, 8);
          this.status = {
            behind: `Update available on ${t?.branch}: ${s} -> ${l}. Checkout: ${a}`,
            equal: "Windows Tweaks is up to date.",
            ahead: "This installation already contains local changes; no remote update is needed.",
            diverged: "This checkout cannot update automatically. Your current installation was left unchanged.",
            equivalent: "Windows Tweaks is up to date."
          }[i] || `Unable to determine update status for ${a}.`;
        }
      } catch {
        this.updateInfo = null, e && (this.error = "", this.status = "Update check is temporarily unavailable. Try again later.");
      } finally {
        this.updateChecking = !1;
      }
    }
  }
  async openRepository(e = !1) {
    try {
      await window.pywebview.api.open_repository(e);
    } catch (t) {
      this.error = String(t);
    }
  }
  openPalette(e, t, i = null, a = {}) {
    this.palette = { title: e, text: t, action: i, payload: a };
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
    return d`<nav>${He.map((t) => {
      let i = t.group !== e ? d`<div class="nav-group">${t.group}</div>` : "";
      return e = t.group, d`
        ${i}
        <button
          class=${this.page === t.name ? "active" : ""}
          aria-current=${this.page === t.name ? "page" : "false"}
          @click=${() => this.load(t.name)}
        >${v(t.icon)}<span>${t.name}</span></button>
      `;
    })}</nav>`;
  }
  renderOverview() {
    let e = [
      ["Setup", "sliders", this.data?.setup_saved ? "Choices saved" : "Setup required", "Protect features and review optional removals."],
      ["Registry", "registry", `${this.data?.selected_tweaks || 0} tweaks selected`, "Compare current and suggested values."],
      ["Apps", "apps", `${this.data?.selected_apps || 0} apps selected`, "Keep, protect, or mark apps for removal."],
      ["Services", "services", "Inspect service state", "Review startup, dependencies, and details."],
      ["Visual effects", "visual-effects", "Tune visual performance", "Control animation, dragging, shadows, and fonts."],
      ["Power & sleep", "power", "Tune power behavior", "Choose a plan and set AC/DC inactivity timeouts."],
      ["Startup", "startup", "Review startup entries", "Separate shortcuts and scheduled tasks."],
      ["Cleanup", "cleanup", "Review cleanup categories", "Run supported cleanup operations."],
      ["Registry backups", "backup", `${this.data?.backups || 0} complete`, "Inspect and restore recovery points."],
      ["Audit log", "audit", "Review local history", "See approved operations and results."]
    ];
    return d`<div class="overview-grid">${e.map(([t, i, a, s]) => d`
      <article class="card overview-card" role="button" tabindex="0"
        aria-label=${`Open ${t}`}
        @click=${() => this.load(t)}
        @keydown=${(l) => {
      (l.key === "Enter" || l.key === " ") && (l.preventDefault(), this.load(t));
    }}>
        <div class="overview-icon">${v(i)}</div>
        <h3>${t}</h3><p class="overview-summary">${a}</p><p>${s}</p>
      </article>
    `)}</div>`;
  }
  renderSetup() {
    let e = this.data?.preferences || {};
    if (this.data?.setup_saved && !this.editingSetup) {
      let p = this.data?.device_profile || {}, h = p.disks || [], u = $.map((n) => `${n.title}: ${!!e[n.key] != !!n.inverted ? n.yes : n.no}`);
      return d`
        <div class="wizard setup-complete">
          <div class="setup-complete-header">
            <div>
              <div class="complete-mark">${v("check")} Setup complete</div>
              <h2>${p.computer_name || "Your computer"} is ready</h2>
              <p class="muted">Your preferences are saved. Review the device profile below or revisit setup to adjust choices.</p>
            </div>
            <button class="action" @click=${() => {
        this.editingSetup = !0, this.setupStep = 0;
      }}>Edit setup</button>
          </div>
          <div class="device-map">
            <div class="device-node">
              <div class="device-node-icon">${v("windows")}</div>
              <h3>Operating system</h3>
              <p>${p.operating_system || "Windows"}${p.operating_system_build ? ` \xB7 build ${p.operating_system_build}` : ""}</p>
            </div>
            <div class="device-node">
              <div class="device-node-icon">${v("cpu")}</div>
              <h3>Processor</h3>
              <p>${p.processor || "Not reported"}</p>
              <p>${p.processor_cores || "\u2014"} cores · ${p.logical_processors || "\u2014"} threads</p>
            </div>
            <div class="device-node">
              <div class="device-node-icon">${v("memory")}</div>
              <h3>Memory</h3>
              <p>${D(p.memory_bytes)}</p>
            </div>
            <div class="device-node">
              <div class="device-node-icon">${v("display")}</div>
              <h3>Graphics</h3>
              <p>${(p.graphics || []).join(", ") || "Not reported"}</p>
            </div>
          </div>
          <div class="device-detail-list">
            <div><span>Manufacturer</span><strong>${p.manufacturer || "Not reported"}</strong></div>
            <div><span>Model</span><strong>${p.model || "Not reported"}</strong></div>
            <div><span>Storage</span><strong>${h.length ? h.map((n) => `${n.name || "Drive"} \xB7 ${D(n.size_bytes)}${n.media_type ? ` ${n.media_type}` : ""}`).join(", ") : "Not reported"}</strong></div>
            <div><span>Inventory</span><strong>${W(p.inventory_cache) || "Device profile loaded"}</strong></div>
          </div>
          <h3 style="margin: 24px 0 10px">Saved protection choices</h3>
          <div class="wizard-review">${u.map((n) => d`<div>${n}</div>`)}</div>
        </div>
      `;
    }
    if (this.setupStep >= $.length)
      return d`
        <div class="wizard">
          <div class="wizard-step">Step ${$.length + 1} of ${$.length + 1}</div>
          <h2>Review your setup</h2>
          <p>These choices protect features and select defaults. Nothing changes until you review and apply the resulting tweaks later.</p>
          <div class="wizard-review">
            ${$.map((p) => {
        let h = !!e[p.key], u = p.inverted ? !h : h;
        return d`<div><strong>${p.title}</strong><br>${u ? p.yes : p.no}</div>`;
      })}
            <div><strong>Registry defaults</strong><br>${this.setupReview?.registry_defaults ?? "Reviewing..."} suggested tweaks</div>
            <div><strong>App removals</strong><br>${(this.data.selected_apps || []).length} preserved selections</div>
          </div>
          <div class="wizard-actions">
            <button class="action" @click=${() => {
        this.setupStep -= 1;
      }}>Back</button>
            <button class="action primary" @click=${() => this.perform("save_setup", {
        preferences: this.data.preferences,
        selected_apps: this.data.selected_apps || []
      })}>Save setup</button>
          </div>
        </div>`;
    let t = $[this.setupStep], i = !!e[t.key], a = t.inverted ? !i : i, s = (p) => {
      this.data.preferences[t.key] = t.inverted ? !p : p, this.requestUpdate();
    }, l = async () => {
      if (this.setupStep < $.length - 1) {
        this.setupStep += 1;
        return;
      }
      try {
        this.setupReview = await window.pywebview.api.setup_preview(this.data.preferences), this.setupStep += 1;
      } catch (p) {
        this.error = String(p);
      }
    };
    return d`
      <div class="wizard">
        <div class="wizard-progress">${$.map((p, h) => d`
          <span class=${h <= this.setupStep ? "complete" : ""}></span>
        `)}</div>
        <div class="wizard-step">Step ${this.setupStep + 1} of ${$.length + 1}</div>
        <h2>${t.title}</h2>
        <p>${t.description}</p>
        <div class="wizard-choices">
          <button class="wizard-choice ${a ? "active" : ""}" @click=${() => s(!0)}>
            ${t.yes}
          </button>
          <button class="wizard-choice ${a ? "" : "active"}" @click=${() => s(!1)}>
            ${t.no}
          </button>
        </div>
        <div class="wizard-actions">
          <button class="action" ?disabled=${this.setupStep === 0}
            @click=${() => {
      this.setupStep -= 1;
    }}>Back</button>
          <button class="action primary" @click=${l}>
            ${this.setupStep === $.length - 1 ? "Review choices" : "Continue"}
          </button>
        </div>
      </div>`;
  }
  renderRegistry() {
    let e = this.data?.results || [], t = e.flatMap(
      (o) => (o.values || []).map((g) => ({
        key: `${o.id}\0${g.name}`,
        item: o,
        value: g
      }))
    ), i = this.registryQuery.trim().toLowerCase(), a = t.filter((o) => {
      let f = {
        name: `${o.item.description || ""} ${o.item.id}`,
        description: o.item.description || "",
        id: o.item.id || "",
        value: o.value.name || "",
        path: `${o.item.hive || ""} ${o.item.subkey || ""}`,
        all: `${o.item.description || ""} ${o.item.id || ""} ${o.value.name || ""} ${o.item.hive || ""} ${o.item.subkey || ""}`
      }[this.registrySearchField].toLowerCase();
      return (!i || f.includes(i)) && (!this.registryStatus || o.value.status === this.registryStatus);
    }), s = a.filter(
      (o) => !(o.item.protected_by || []).length
    ), l = t.filter((o) => this.selected.has(o.key)), p = [...new Set(l.map((o) => o.item.id))], h = (o, g) => {
      let f = new Set(this.selected);
      for (let x of t)
        x.item.id === o.id && (g ? f.add(x.key) : f.delete(x.key));
      this.selected = f, this.bulkOption = "";
    }, u = (o) => {
      let g = new Set(this.selected);
      for (let f of s)
        o ? g.add(f.key) : g.delete(f.key);
      this.selected = g, this.bulkOption = "";
    }, n = async (o, g) => {
      o.value.desired = g, this.requestUpdate();
      try {
        await window.pywebview.api.perform("set_registry_values", {
          values: [{
            tweak_id: o.item.id,
            name: o.value.name,
            value: g
          }]
        }), this.status = `Saved option for ${o.item.id}.`;
      } catch (f) {
        this.error = String(f), await this.load("Registry");
      }
    }, c = (o) => o === "already_set" ? d`<span class="state-mark good" title=${o} aria-label=${o}>${v("check")}</span>` : o === "failed" ? d`<span class="state-mark failed" title=${o} aria-label=${o}>${v("error")}</span>` : o === "differs" || o === "pending" ? d`<span class="state-mark attention" title=${o} aria-label=${o}>${v("warning")}</span>` : d`<span class="state-mark" title=${o} aria-label=${o}>${v("skipped")}</span>`;
    return d`
      <div class="toolbar list-controls">
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Registry")}>Refresh</button>
        <input
          type="search"
          placeholder="Filter tweaks or values"
          value=${this.registryQuery}
          @input=${(o) => this.setListFilter("registryQuery", o.target.value)}
          style="min-width: 220px; min-height: 36px; border: 1px solid #cfd7e3; border-radius: 8px; padding: 7px 10px;"
        >
        <select @change=${(o) => this.setListFilter("registrySearchField", o.target.value)}>
          <option value="name" ?selected=${this.registrySearchField === "name"}>Name</option>
          <option value="description" ?selected=${this.registrySearchField === "description"}>Description</option>
          <option value="id" ?selected=${this.registrySearchField === "id"}>Tweak ID</option>
          <option value="value" ?selected=${this.registrySearchField === "value"}>Value name</option>
          <option value="path" ?selected=${this.registrySearchField === "path"}>Registry path</option>
          <option value="all" ?selected=${this.registrySearchField === "all"}>All fields</option>
        </select>
        <select @change=${(o) => this.setListFilter("registryStatus", o.target.value)}>
          <option value="">All states</option>
          <option value="differs">Differs</option>
          <option value="already_set">Already set</option>
          <option value="pending">Pending</option>
          <option value="failed">Failed</option>
        </select>
        <span class="muted">${p.length} tweak${p.length === 1 ? "" : "s"} selected</span>
        <span class="spacer"></span>
        <button class="action primary" ?disabled=${!p.length} @click=${() => this.openPalette(
      "Apply selected registry changes",
      e.filter((o) => p.includes(o.id)).map((o) => `${o.id}: ${o.status}`).join(`
`),
      "apply_registry",
      { ids: p }
    )}>Review selected</button>
      </div>
      <table class="registry-table"><thead><tr>
        <th><input type="checkbox"
          .checked=${s.length > 0 && s.every((o) => this.selected.has(o.key))}
          aria-label="Apply all registry tweaks"
          @change=${(o) => u(o.target.checked)}> Apply</th>
        <th>Tweak</th><th>Value</th><th>Current</th><th>Suggested</th><th>State</th>
      </tr></thead>
        <tbody>${a.map((o) => d`
          <tr class=${this.selected.has(o.key) ? "selected" : ""}>
            <td><input type="checkbox" .checked=${this.selected.has(o.key)}
              ?disabled=${!!(o.item.protected_by || []).length}
              title=${(o.item.protected_by || []).length ? `Protected by: ${o.item.protected_by.join(", ")}` : ""}
              aria-label=${`Include ${o.item.id} in apply plan`}
              @change=${(g) => h(o.item, g.target.checked)}></td>
            <td>${o.item.description || o.item.id}</td><td>${o.value.name || "(Default)"}</td>
            <td>${JSON.stringify(o.value.current)}</td>
            <td>
              ${JSON.stringify(o.value.desired)}
              ${o.value.options?.length ? d`
              <select @change=${(g) => n(o, JSON.parse(g.target.value))}>
                ${o.value.options.map((g) => d`
                  <option value=${JSON.stringify(g.value)}
                    ?selected=${JSON.stringify(g.value) === JSON.stringify(o.value.desired)}>
                    ${g.label}
                  </option>
                `)}
              </select>
              ` : ""}
            </td>
            <td><div class="registry-state-actions">
              ${c(o.value.status)}
              <button class="action icon-action refresh-row" aria-label=${`Reset ${o.value.name || "default"} to configured value`}
                title=${`Reset ${o.value.name || "default"} to the configured default`}
                @click=${() => this.perform("reset_registry_value", {
      tweak_id: o.item.id,
      name: o.value.name
    })}>
                ${v("sync")}
              </button>
            </div></td></tr>
        `)}</tbody>
      </table>`;
  }
  renderInspectorShell(e, t) {
    return d`
      <aside class="inspector-panel" aria-label=${`${e} details`}>
        <div class="inspector-panel-header">
          <span>${e} details</span>
          <button aria-label="Collapse details" title="Collapse details"
            @click=${() => this.toggleInspector()}>${v("close")}</button>
        </div>
        ${t}
      </aside>
      <div class="inspector-divider" role="separator" tabindex="0"
        aria-label="Resize details panel"
        aria-orientation="vertical"
        aria-valuemin="260" aria-valuemax="560" aria-valuenow=${this.inspectorWidth}
        @pointerdown=${(i) => this.startInspectorResize(i)}
        @keydown=${(i) => this.resizeInspectorWithKeyboard(i)}></div>
    `;
  }
  renderAppInspector(e) {
    return e ? d`
      <div class="service-details">
        <div class="service-detail-header">
          <div class="service-detail-heading">
            <h3>${Ce(e)}</h3>
            <p>${e.manifest_description || e.description || "No description reported."}</p>
          </div>
        </div>
        <dl class="app-detail-block">
          <dt>Package</dt><dd>${e.name}</dd>
          <dt>Full package name</dt><dd>${e.package_full_name || "Unknown"}</dd>
          <dt>Publisher</dt><dd>${q(e)}</dd>
          <dt>Version</dt><dd>${e.version || "Unknown"} · ${e.architecture || "Unknown architecture"}</dd>
          <dt>Installed</dt><dd>${e.installed_at || "Unknown"}</dd>
          <dt>Storage</dt><dd>${D((e.install_size_bytes || 0) + (e.data_size_bytes || 0))}
            across ${e.install_file_count || 0} files</dd>
          <dt>Applications</dt><dd>${(e.applications || []).map((t) => t.id || t.executable).filter(Boolean).join(", ") || "None reported"}</dd>
          <dt>Capabilities</dt><dd>${(e.capabilities || []).join(", ") || "None reported"}</dd>
          <dt>Extensions</dt><dd>${(e.extensions || []).join(", ") || "None reported"}</dd>
          <dt>Dependencies</dt><dd>${(e.dependencies || []).map((t) => t.name).join(", ") || "None reported"}</dd>
          <dt>Supported OS</dt><dd>${e.os_min_version || "Unknown"} – ${e.os_max_version_tested || "Unknown"}</dd>
          <dt>Install state</dt><dd>${(e.package_users || []).map((t) => `${t.user}: ${t.state}`).join(", ") || e.package_status || "Unknown"}</dd>
          <dt>Data locations</dt><dd>${(e.data_locations || []).map(
      (t) => `${t.name}: ${D(t.size_bytes)}, ${t.file_count || 0} files \u2014 ${t.path}`
    ).join(" \xB7 ") || "None reported"}</dd>
        </dl>
      </div>
    ` : d`<div class="service-details"><p>Select an app to inspect its package details.</p></div>`;
  }
  renderApps() {
    let e = this.data?.packages || [], t = this.data?.inventory_cache, i = t?.checked_at ? Math.max(0, Math.floor((Date.now() - new Date(t.checked_at).getTime()) / 1e3)) : 0, a = this.appQuery.trim().toLowerCase(), s = e.filter((n) => {
      let o = {
        name: n.manifest_display_name || n.name || "",
        package: n.name || "",
        description: n.manifest_description || n.description || "",
        publisher: n.manifest_publisher_display_name || n.publisher || "",
        identity: n.package_full_name || n.family || "",
        all: [
          n.manifest_display_name,
          n.name,
          n.manifest_description,
          n.description,
          n.manifest_publisher_display_name,
          n.publisher,
          n.package_full_name,
          n.family,
          n.version,
          ...n.capabilities || [],
          ...n.extensions || [],
          ...(n.dependencies || []).map((g) => g.name)
        ].filter(Boolean).join(" ")
      }[this.appSearchField].toLowerCase();
      return (!a || o.includes(a)) && (!this.appCategory || n.is_new && this.appCategory === "new" || !n.is_new && n.classification === this.appCategory);
    }), l = Math.max(1, Math.ceil(s.length / this.appPageSize));
    this.appPage = Math.min(this.appPage, l);
    let p = (this.appPage - 1) * this.appPageSize, h = s.slice(p, p + this.appPageSize), u = h.find((n) => n.name === this.selectedAppName) || h[0];
    return d`
      <div class="list-controls">
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Apps")}>Refresh</button>
        <input type="search" placeholder="Search apps" value=${this.appQuery}
          @input=${(n) => this.setListFilter("appQuery", n.target.value)}>
        <select @change=${(n) => this.setListFilter("appSearchField", n.target.value)}>
          <option value="name" ?selected=${this.appSearchField === "name"}>Display name</option>
          <option value="package" ?selected=${this.appSearchField === "package"}>Package name</option>
          <option value="description" ?selected=${this.appSearchField === "description"}>Description</option>
          <option value="publisher" ?selected=${this.appSearchField === "publisher"}>Publisher</option>
          <option value="identity" ?selected=${this.appSearchField === "identity"}>Package identity</option>
          <option value="all" ?selected=${this.appSearchField === "all"}>All fields</option>
        </select>
        <select @change=${(n) => this.setListFilter("appCategory", n.target.value)}>
          <option value="">All categories</option>
          <option value="new">New</option>
          <option value="recommended">Recommended</option>
          <option value="candidate">Candidate</option>
          <option value="protected">Protected</option>
          <option value="other">Other</option>
        </select>
        <select aria-label="Usage history range"
          @change=${(n) => this.setAppUsageDays(Number.parseInt(n.target.value, 10))}>
          <option value="7" ?selected=${this.appUsageDays === 7}>Usage: 7 days</option>
          <option value="30" ?selected=${this.appUsageDays === 30}>Usage: 30 days</option>
          <option value="90" ?selected=${this.appUsageDays === 90}>Usage: 90 days</option>
        </select>
        <select aria-label="Metric aggregation"
          @change=${(n) => this.setMetricMode(n.target.value)}>
          <option value="avg" ?selected=${this.metricMode === "avg"}>Metrics: Average</option>
          <option value="min" ?selected=${this.metricMode === "min"}>Metrics: Minimum</option>
          <option value="max" ?selected=${this.metricMode === "max"}>Metrics: Maximum</option>
        </select>
        <span class="count">${s.length} of ${e.length} apps</span>
        <span class="count">Page ${this.appPage} of ${l}</span>
        <button class="action" ?disabled=${this.appPage <= 1 || this.appDetailsLoading}
          @click=${async () => {
      this.appPage -= 1, await this.loadAppDetails(
        s.slice((this.appPage - 1) * this.appPageSize, this.appPage * this.appPageSize)
      );
    }}>
          Previous
        </button>
        <button class="action" ?disabled=${this.appPage >= l || this.appDetailsLoading}
          @click=${async () => {
      this.appPage += 1, await this.loadAppDetails(
        s.slice((this.appPage - 1) * this.appPageSize, this.appPage * this.appPageSize)
      );
    }}>
          Next
        </button>
        ${this.appDetailsLoading ? d`<span class="count">Loading page details...</span>` : ""}
        ${t ? d`
          <span class="count">
            ${t.cached ? "Cached" : "Fresh"} · ${i < 60 ? `${i}s` : `${Math.floor(i / 60)}m`} old
            · refreshes after ${t.ttl_seconds / 60}m
          </span>
        ` : ""}
      </div>
      <div class="content-inspector ${this.inspectorOpen ? "" : "collapsed"}"
        style=${`--inspector-width: ${this.inspectorWidth}px; position: relative`}>
        ${this.renderInspectorShell("App", this.renderAppInspector(u))}
        <div class="inspector-content">
          ${this.inspectorOpen ? "" : d`
            <button class="action inspector-reopen" @click=${() => this.toggleInspector()}>
              Details
            </button>`}
      <div class="app-store-grid">${h.map((n) => {
      let c = Ce(n), o = this.appSamples.get(n.name) || [], g = o.at(-1), f = H(o, "cpu_percent", this.metricMode), x = H(o, "memory_bytes", this.metricMode);
      return d`
      <article class="card app-card ${u?.name === n.name ? "selected" : ""}"
        tabindex="0" aria-label=${`Inspect ${c}`}
        @click=${() => {
        this.selectedAppName = n.name, this.inspectorOpen = !0;
      }}
        @keydown=${(b) => {
        b.target === b.currentTarget && (b.key === "Enter" || b.key === " ") && (b.preventDefault(), this.selectedAppName = n.name, this.inspectorOpen = !0);
      }}>
        ${n.is_new ? d`<span class="new-indicator" title="New since the previous app inventory"
          aria-label="New app"></span>` : ""}
        <div class="app-identity">
          <div class="app-icon" style=${`--app-color: ${Ke(n.name)}`}>
            ${n.manifest_logo_base64 ? d`<img src=${`data:${n.manifest_logo_mime || "image/png"};base64,${n.manifest_logo_base64}`} alt="">` : Qe(n)}
          </div>
          <div class="app-name">
            <h3>${c}</h3>
            <small class="app-publisher">
              <span class="publisher-mark" title=${q(n)} aria-label=${`Publisher: ${q(n)}`}>
                ${Ye(n)}
              </span>
              ${n.classification === "protected" ? "Protected" : n.classification}
            </small>
          </div>
        </div>
        <p class="app-summary">${n.manifest_description || n.description || "No description reported."}</p>
        <div class="app-stats">
          <span>${D((n.install_size_bytes || 0) + (n.data_size_bytes || 0))}</span>
          <span>${g?.running ? `${g.process_count} running` : "Idle"}</span>
          <span>${f === null ? "No CPU history" : `${f.toFixed(1)}% CPU`}</span>
          <span>${x === null ? "No memory history" : `${Math.round(x / 1048576)} MB`}</span>
        </div>
        <div class="app-actions">
          <button class="action icon-action ${this.appLiveLoading === n.name ? "button-busy" : ""}"
            ?disabled=${!!this.appLiveLoading}
            aria-label="Sample app usage" title="Sample CPU, memory, and disk usage"
            @click=${(b) => {
        b.stopPropagation(), this.sampleAppUsage(n);
      }}>
            ${v("sync")}
          </button>
          <button class="action icon-action" aria-label="Network access" title="Review network access"
            @click=${(b) => {
        b.stopPropagation(), this.showAppNetwork(n);
      }}>
            ${v("network")}
          </button>
          <button class="action icon-action" aria-label="Keep app" title="Keep app"
            @click=${(b) => {
        b.stopPropagation(), this.perform("app_decision", { names: [n.name], decision: "deselect" });
      }}>
            ${v("check")}
          </button>
          <button class="action icon-action" aria-label="Always keep app" title="Always keep app"
            @click=${(b) => {
        b.stopPropagation(), this.perform("app_decision", { names: [n.name], decision: "protect" });
      }}>
            ${v("shield")}
          </button>
          <button class="action icon-action" aria-label="Mark app for removal"
            title=${n.protected_by ? `Protected: ${n.protected_by}` : "Mark for removal"}
            ?disabled=${!!n.protected_by}
            @click=${(b) => {
        b.stopPropagation(), this.perform("app_decision", { names: [n.name], decision: "select" });
      }}>
            ${v("trash")}
          </button>
        </div>
      </article>
      `;
    })}</div>
        </div>
      </div>
      <div class="pagination">
        <button class="action" ?disabled=${this.appPage <= 1 || this.appDetailsLoading}
          @click=${async () => {
      this.appPage -= 1, await this.loadAppDetails(
        s.slice((this.appPage - 1) * this.appPageSize, this.appPage * this.appPageSize)
      );
    }}>
          Previous
        </button>
        <span class="muted">Page ${this.appPage} of ${l} · Showing ${p + 1}-${Math.min(p + this.appPageSize, s.length)} of ${s.length}</span>
        <button class="action" ?disabled=${this.appPage >= l || this.appDetailsLoading}
          @click=${async () => {
      this.appPage += 1, await this.loadAppDetails(
        s.slice((this.appPage - 1) * this.appPageSize, this.appPage * this.appPageSize)
      );
    }}>
          Next
        </button>
      </div>`;
  }
  renderServices() {
    let e = this.data?.items || [], t = this.serviceQuery.trim().toLowerCase(), i = e.filter((c) => {
      let g = {
        name: c.display_name || c.name || "",
        service: c.name || "",
        description: c.description || "",
        dependencies: (c.dependencies || []).join(" "),
        all: [
          c.display_name,
          c.name,
          c.description,
          ...c.dependencies || []
        ].filter(Boolean).join(" ")
      }[this.serviceSearchField].toLowerCase();
      return (!t || g.includes(t)) && (!this.serviceState || c.state?.toLowerCase() === this.serviceState);
    }), a = Math.max(1, Math.ceil(i.length / this.servicePageSize));
    this.servicePage = Math.min(this.servicePage, a);
    let s = (this.servicePage - 1) * this.servicePageSize, l = i.slice(s, s + this.servicePageSize), p = i.find((c) => c.name === this.selectedServiceName), h = p ? this.serviceSamples.get(p.name) || [] : [], u = h.at(-1), n = p ? d`
      <article class="service-details">
        <div class="service-detail-header">
          <div class="service-detail-heading">
            <h3>${p.display_name || p.name}</h3>
            <p>${p.description || "No description reported."}</p>
          </div>
          <button class="action compact-action ${this.serviceLiveLoading === p.name ? "button-busy" : ""}"
            ?disabled=${!!this.serviceLiveLoading}
            @click=${() => this.sampleServiceUsage(p)}>
            ${this.serviceLiveLoading === p.name ? "Sampling" : "Sample CPU"}
          </button>
        </div>
        <div class="service-detail-grid">
          <div><span>Name</span><strong>${p.name}</strong></div>
          <div><span>Type</span><strong>${p.service_type || "Unknown"}</strong></div>
          <div><span>Dependencies</span><strong>${(p.dependencies || []).join(", ") || "None"}</strong></div>
          <div><span>Compatibility</span><strong>${p.compatibility?.reason || "Available"}</strong></div>
          <div><span>Process</span><strong>${p.process_id ? `${p.process_id}${p.shared_process ? " \xB7 shared host" : ""}` : "Not running"}</strong></div>
          <div><span>Memory</span><strong>${Math.round((p.memory_bytes || 0) / 1048576)} MB</strong></div>
          <div><span>Executable</span><strong>${p.executable_bytes ? `${Math.round(p.executable_bytes / 1048576)} MB` : "Not reported"}</strong></div>
        </div>
        <p class="muted">${u ? u.shared_process ? "Shared host process: CPU/memory may include other services." : "Process usage sampled." : "CPU requires a one-second on-demand sample."}</p>
        ${u ? d`
          <div class="spark-grid">
            <div>
              <strong>CPU ${u.cpu_percent == null ? "\u2014" : `${u.cpu_percent.toFixed(1)}%`}</strong>
              ${oe(h.map((c) => c.cpu_percent), "#0b57d0")}
            </div>
            <div>
              <strong>Memory ${u.memory_bytes == null ? "\u2014" : `${Math.round(u.memory_bytes / 1048576)} MB`}</strong>
              ${oe(h.map((c) => c.memory_bytes), "#087f8c")}
            </div>
            <div>
              <strong>Executable ${u.executable_bytes == null ? "\u2014" : `${Math.round(u.executable_bytes / 1048576)} MB`}</strong>
              ${oe(h.map((c) => c.executable_bytes), "#7c3aed")}
            </div>
          </div>
        ` : ""}
      </article>
    ` : d``;
    return d`
      <div class="service-controls list-controls">
        <input type="search" placeholder="Search services" value=${this.serviceQuery}
          @input=${(c) => this.setListFilter("serviceQuery", c.target.value)}>
        <select @change=${(c) => this.setListFilter("serviceSearchField", c.target.value)}>
          <option value="name" ?selected=${this.serviceSearchField === "name"}>Display name</option>
          <option value="service" ?selected=${this.serviceSearchField === "service"}>Service name</option>
          <option value="description" ?selected=${this.serviceSearchField === "description"}>Description</option>
          <option value="dependencies" ?selected=${this.serviceSearchField === "dependencies"}>Dependencies</option>
          <option value="all" ?selected=${this.serviceSearchField === "all"}>All fields</option>
        </select>
        <select @change=${(c) => this.setListFilter("serviceState", c.target.value)}>
          <option value="">All states</option>
          <option value="running">Running</option>
          <option value="stopped">Stopped</option>
        </select>
        <select aria-label="Metric aggregation"
          @change=${(c) => this.setMetricMode(c.target.value)}>
          <option value="avg" ?selected=${this.metricMode === "avg"}>Metrics: Average</option>
          <option value="min" ?selected=${this.metricMode === "min"}>Metrics: Minimum</option>
          <option value="max" ?selected=${this.metricMode === "max"}>Metrics: Maximum</option>
        </select>
        <span class="muted">${i.length} of ${e.length} services</span>
        <span class="muted">Page ${this.servicePage} of ${a}</span>
        <button class="action" ?disabled=${this.servicePage <= 1}
          @click=${() => {
      this.servicePage -= 1;
    }}>Previous</button>
        <button class="action" ?disabled=${this.servicePage >= a}
          @click=${() => {
      this.servicePage += 1;
    }}>Next</button>
        <span class="spacer"></span>
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Services")}>Refresh</button>
      </div>
      <div class="content-inspector ${this.inspectorOpen ? "" : "collapsed"}"
        style=${`--inspector-width: ${this.inspectorWidth}px; position: relative`}>
        ${this.renderInspectorShell("Service", n)}
        <div class="inspector-content">
          ${this.inspectorOpen ? "" : d`
            <button class="action inspector-reopen" @click=${() => this.toggleInspector()}>
              Details
            </button>`}
      <table class="services-table"><thead><tr><th></th><th>Service</th><th>Startup</th><th>State</th><th>CPU ${this.metricMode}</th><th>Memory ${this.metricMode}</th><th>Dependencies</th><th></th></tr></thead>
      <tbody>${l.map((c) => {
      let o = this.serviceSamples.get(c.name) || [], g = H(o, "cpu_percent", this.metricMode), f = H(o, "memory_bytes", this.metricMode) ?? c.memory_bytes, x = c.state?.toLowerCase() === "running", b = c.start_mode?.toLowerCase() === "disabled", le = c.compatibility?.state === "not_applicable", pe = (Pe, Ee) => this.openPalette(
        `${Ee} ${c.display_name || c.name}`,
        `Service: ${c.name}
Current state: ${c.state}
Startup: ${c.start_mode}`,
        "service",
        { name: c.name, action: Pe }
      );
      return d`
        <tr class=${p?.name === c.name ? "selected" : ""}
          @click=${() => {
        this.selectedServiceName = c.name, this.inspectorOpen = !0, this.requestUpdate();
      }}>
          <td><input type="radio" name="selected-service" .checked=${p?.name === c.name}
            aria-label=${`Select ${c.display_name || c.name}`}></td>
          <td>${c.display_name || c.name}</td>
          <td>${c.start_mode}</td><td>${c.state}${c.delayed_auto ? " \xB7 delayed auto" : ""}</td>
          <td>${g === null ? "\u2014" : `${g.toFixed(1)}%`}</td>
          <td>${f ? `${Math.round(f / 1048576)} MB` : "\u2014"}</td>
          <td>${(c.dependencies || []).join(", ") || "None"}</td>
          <td>
            <span class="row-actions">
              <button class="action" ?disabled=${le && x}
                @click=${() => pe(x ? "stop" : "start", x ? "Stop" : "Start")}>
                ${x ? "Stop" : "Start"}
              </button>
              <button class="action" ?disabled=${le && !b}
                @click=${() => pe(b ? "enable" : "disable", b ? "Enable startup for" : "Disable")}>
                ${b ? "Enable" : "Disable"}
              </button>
            </span>
          </td></tr>`;
    })}</tbody></table>
        </div>
      </div>`;
  }
  renderStartup() {
    let e = this.data?.items || [], t = [
      ["Startup items", e.filter((i) => i.provider !== "task")],
      ["Task Scheduler", e.filter((i) => i.provider === "task")]
    ];
    return d`
      <div class="toolbar">
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Startup")}>Refresh</button>
        <span class="count">${W(this.data?.inventory_cache)}</span>
      </div>
      ${t.map(([i, a]) => d`
      <section style="margin-bottom: 24px">
        <h2>${i}</h2>
        <table><thead><tr><th>Item</th><th>Context</th><th>State</th><th>Source</th><th></th></tr></thead>
          <tbody>${a.map((s) => d`
            <tr><td>${s.name}</td><td>${s.target_exists === !1 ? "Broken reference" : "Available"}</td>
              <td>${s.enabled ? "Enabled" : "Disabled"}</td><td>${s.source}</td>
              <td>${s.can_toggle ? d`<button class="action" @click=${() => this.openPalette(
      `${s.enabled ? "Disable" : "Enable"} ${s.name}`,
      `${s.command || ""}
Source: ${s.source}`,
      "startup",
      { id: s.id, enabled: !s.enabled }
    )}>${s.enabled ? "Disable" : "Enable"}</button>` : d`
                <span class="chip" tabindex="0"
                  title="Startup-folder shortcuts are shown for inspection. This release cannot safely toggle the shortcut provider without moving or deleting the shortcut file.">
                  Read only
                </span>
              `}</td></tr>
          `)}</tbody>
        </table>
      </section>
    `)}`;
  }
  renderVisualEffects() {
    let e = this.data?.items || [];
    return d`
      <div class="visual-grid">${e.map((t) => d`
        <article class="card">
          <span class="chip">${t.enabled ? "Enabled" : "Disabled"}</span>
          <h3 style="margin-top: 10px">${t.name}</h3>
          <p>${t.description}</p>
          <button
            class="action ${t.enabled ? "" : "primary"}"
            @click=${() => this.openPalette(
      `${t.enabled ? "Disable" : "Enable"} ${t.name}`,
      `${t.description}

This changes the current Windows visual effect and is reversible.`,
      "visual_effect",
      { id: t.id, enabled: !t.enabled }
    )}
          >${t.enabled ? "Disable" : "Enable"}</button>
        </article>
      `)}</div>`;
  }
  renderPower() {
    let e = this.data?.plans || [], t = this.data?.settings || [];
    return d`
      <div class="toolbar">
        <button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Power & sleep")}>Refresh</button>
        <span class="count">${W(this.data?.inventory_cache)}</span>
      </div>
      <div class="card power-plan">
        <div>
          <h3>Active power plan</h3>
          <select value=${this.data?.active_plan || ""}
            @change=${(i) => {
      this.data.active_plan = i.target.value, this.requestUpdate();
    }}>
            ${e.map((i) => d`
              <option value=${i.id} ?selected=${i.id === this.data?.active_plan}>${i.name}</option>
            `)}
          </select>
        </div>
        <span class="spacer"></span>
        <button class="action primary" @click=${() => this.openPalette(
      "Change active power plan",
      `Activate ${e.find((i) => i.id === this.data.active_plan)?.name || this.data.active_plan}?`,
      "power_plan",
      { plan: this.data.active_plan }
    )}>Apply plan</button>
      </div>
      <div class="power-grid">${t.map((i) => d`
        <article class="card power-card">
          <h3>${i.name}</h3>
          <p>${i.description}</p>
          <div class="power-inputs">
            <label>Plugged in (minutes)
              <input type="number" min="0" step="1" value=${i.ac_minutes}
                @input=${(a) => {
      i.ac_minutes = Number.parseInt(a.target.value, 10) || 0;
    }}>
            </label>
            <label>On battery (minutes)
              <input type="number" min="0" step="1" value=${i.dc_minutes}
                @input=${(a) => {
      i.dc_minutes = Number.parseInt(a.target.value, 10) || 0;
    }}>
            </label>
          </div>
          <button class="action" @click=${() => this.openPalette(
      `Update ${i.name}`,
      `Plugged in: ${i.ac_minutes} minute(s)
On battery: ${i.dc_minutes} minute(s)

Use 0 for never.`,
      "power_timeout",
      { id: i.id, ac_minutes: i.ac_minutes, dc_minutes: i.dc_minutes }
    )}>Apply</button>
        </article>
      `)}</div>`;
  }
  renderCleanup() {
    let e = this.data?.items || [], t = e.filter((s) => s.supported), i = (s) => this.openPalette(
      `Run ${s.length} cleanup action${s.length === 1 ? "" : "s"}`,
      s.map((l) => `${l.name}
  ${l.description}`).join(`

`) + `

Recent and locked files are excluded.`,
      "cleanup",
      { ids: s.map((l) => l.id) }
    ), a = async () => {
      this.appDataLoading = !0, this.error = "";
      try {
        this.appData = await window.pywebview.api.analyze_app_data();
      } catch (s) {
        this.error = String(s);
      } finally {
        this.appDataLoading = !1;
      }
    };
    return d`
      <div class="toolbar"><button class="action" ?disabled=${this.loading} @click=${() => this.refresh("Cleanup")}>Refresh</button>
        <button class="action primary" ?disabled=${!t.length} @click=${() => i(t)}>Run all</button>
        <button class="action" ?disabled=${this.appDataLoading} @click=${a}>
          ${this.appDataLoading ? "Analyzing..." : "Analyze app data"}
        </button>
        <span>${t.length} compatible categories · ${W(this.data?.inventory_cache)}</span>
      </div>
      <div class="cleanup-grid">${e.map((s) => d`
        <article class="card cleanup-card ${s.supported ? "" : "unavailable"}">
          <span class="cleanup-info" tabindex="0" aria-label=${s.description}>i
            <span class="tooltip">${s.description}</span>
          </span>
          <div class="icon">${v(
      s.id === "recycle-bin" ? "trash" : s.id === "delivery-optimization" ? "sync" : s.id === "old-windows-temp" ? "windows" : s.id === "old-crash-dumps" ? "crash" : "files"
    )}</div>
          <h3>${s.name}</h3>
          <div class="details">${s.item_count == null ? "Size reported during cleanup" : `${s.item_count} items`}
            ${s.size_bytes == null ? "" : ` \xB7 ${Math.round(s.size_bytes / 1048576)} MB`}</div>
          <button class="action primary" ?disabled=${!s.supported} @click=${() => i([s])}>Run</button>
        </article>
      `)}</div>
      ${this.appData ? d`
        <section style="margin-top: 22px">
          <h2>App data inspection</h2>
          <p class="lede">
            ${Math.round(this.appData.summary.total_bytes / 1048576)} MB across the largest app folders;
            ${Math.round(this.appData.summary.known_cache_bytes / 1048576)} MB is in identified caches.
            This report does not delete anything.
          </p>
          <table><thead><tr><th>Owner / cache</th><th>Location</th><th>Type</th><th>Size</th><th>Files</th></tr></thead>
            <tbody>${this.appData.items.map((s) => d`
              <tr><td>${s.name}</td><td class="muted">${s.path}</td>
                <td><span class="chip">${s.kind === "known-cache" ? "Regenerable cache" : "Application data"}</span></td>
                <td>${Math.round(s.size_bytes / 1048576)} MB</td><td>${s.file_count}</td>
              </tr>
            `)}</tbody>
          </table>
        </section>
      ` : ""}`;
  }
  renderBackups() {
    let e = this.data?.backups || [];
    return d`
      <div class="toolbar">
        <button class="action" @click=${() => this.openPalette(
      "Import registry backup",
      "Choose a portable Windows Tweaks backup archive. Import validates and stores it; it does not apply registry values.",
      "backup_import",
      {}
    )}>Import backup</button>
      </div>
      <table><thead><tr><th>Created</th><th>Source</th><th>Values</th><th>Complete</th><th>Path</th><th></th></tr></thead>
      <tbody>${e.map((t) => d`<tr><td>${t.created_at}</td><td>${t.source}</td>
        <td>${t.value_count ?? "-"}</td><td>${t.complete ? "yes" : "no"}</td><td class="muted">${t.path}</td>
        <td><span class="row-actions">
          <button class="action" ?disabled=${!t.complete} @click=${() => this.openPalette(
      "Restore registry backup",
      `Restore ${t.value_count || 0} values from ${t.created_at}? Current values are captured into a new backup first.`,
      "backup_restore",
      { path: t.path }
    )}>Restore</button>
          <button class="action" ?disabled=${!t.complete} @click=${() => this.perform(
      "backup_export",
      { path: t.path }
    )}>Export</button>
        </span></td></tr>`)}</tbody></table>`;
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
    return this.page === "Overview" ? this.renderOverview() : this.page === "Setup" ? this.renderSetup() : this.page === "Registry" ? this.renderRegistry() : this.page === "Apps" ? this.renderApps() : this.page === "Services" ? this.renderServices() : this.page === "Visual effects" ? this.renderVisualEffects() : this.page === "Power & sleep" ? this.renderPower() : this.page === "Startup" ? this.renderStartup() : this.page === "Cleanup" ? this.renderCleanup() : this.page === "Registry backups" ? this.renderBackups() : this.page === "Audit log" ? this.renderAudit() : this.renderAbout();
  }
  render() {
    return d`
      <div class="shell">
        <aside>
          <img class="brand-icon" src="./brand-icon.png" alt="">
          <div class="brand">Windows Tweaks</div>
          <div class="preview">
            DESKTOP PREVIEW${this.appVersion ? ` \xB7 v${this.appVersion}` : ""}
          </div>
          ${this.renderNavigation()}
          <div class="github-footer">
            <button type="button" aria-label="Open Windows Tweaks on GitHub"
              title="Open project on GitHub" @click=${() => this.openRepository(!1)}>
              ${v("github")}
            </button>
            <button type="button" aria-label="Open GitHub stargazers page"
              title="Open the page where you can star the project" @click=${() => this.openRepository(!0)}>
              ${v("star")}
            </button>
          </div>
        </aside>
        <main>
          <header>
            <div><h1>${this.page}</h1><div class="description">${qe[this.page]}</div></div>
            ${this.updateInfo ? d`
              <button class="action update-button ${this.updateInstalling ? "button-busy" : ""}"
                ?disabled=${this.updateInstalling || this.updateChecking}
                @click=${() => this.openPalette(
      this.updateInfo.worktree_clean ? "Install update and restart" : "Update available",
      [
        `An update is available on ${this.updateInfo.branch || "the current branch"}.`,
        "",
        `Current: ${(this.updateInfo.current_commit || "").slice(0, 12)}`,
        `Available: ${(this.updateInfo.remote_commit || "").slice(0, 12)}`,
        `Commits: ${(this.updateInfo.commits || []).length}`,
        this.updateInfo.worktree_clean ? "The checkout is clean and the update is a verified fast-forward." : "The checkout has local changes; resolve them before updating.",
        "",
        ...(this.updateInfo.commits || []).map(
          (e, t) => `${t + 1}. ${e.subject} (${e.commit.slice(0, 8)}, ${e.author})`
        ),
        "",
        "The running GUI will close before pip refreshes the editable installation.",
        "After a successful install, Windows Tweaks will restart automatically.",
        "If pip fails, the helper records the error and restarts the previous GUI."
      ].join(`
`),
      this.updateInfo.worktree_clean ? "update" : null,
      { expected: this.updateInfo }
    )}>${this.updateInstalling ? "Updating..." : "Update available"}</button>
            ` : d`
              <button class="action ${this.updateChecking ? "button-busy" : ""}"
                ?disabled=${this.updateChecking || this.updateInstalling}
                @click=${() => this.checkForUpdates(!0)}>
                ${this.updateChecking ? "Checking..." : "Check updates"}
              </button>
            `}
            <div class="header-actions">
              <button
                class="settings-button"
                aria-label="Appearance settings"
                aria-expanded=${this.settingsOpen ? "true" : "false"}
                @click=${() => {
      this.settingsOpen = !this.settingsOpen;
    }}
              >${v("more")}</button>
              ${this.settingsOpen ? d`
                <div class="settings-popover">
                  <h3>Appearance</h3>
                  <fieldset>
                    <legend>Theme</legend>
                    <div class="theme-options">
                      ${["system", "light", "dark"].map((e) => d`
                        <button class=${this.themeMode === e ? "active" : ""}
                          @click=${() => this.setTheme(e)}>
                          ${e === "system" ? "Auto" : e[0].toUpperCase() + e.slice(1)}
                        </button>
                      `)}
                    </div>
                  </fieldset>
                  <fieldset>
                    <legend>Accent</legend>
                    <div class="accent-options">
                      ${[
      ["blue", "#0b57d0"],
      ["indigo", "#5b5bd6"],
      ["teal", "#087f8c"]
    ].map(([e, t]) => d`
                        <button class=${this.accent === e ? "active" : ""}
                          style="background: ${t}"
                          aria-label=${`${e} accent`}
                          title=${e}
                          @click=${() => this.setAccent(e)}></button>
                      `)}
                    </div>
                  </fieldset>
                  <fieldset>
                    <legend>Usage history</legend>
                    <select @change=${(e) => this.setAppUsageDays(
      Number.parseInt(e.target.value, 10)
    )}>
                      <option value="7" ?selected=${this.appUsageDays === 7}>7 days</option>
                      <option value="30" ?selected=${this.appUsageDays === 30}>30 days</option>
                      <option value="90" ?selected=${this.appUsageDays === 90}>90 days</option>
                    </select>
                  </fieldset>
                  <fieldset>
                    <legend>Activity history</legend>
                    <select @change=${(e) => this.setActivityLimit(
      Number.parseInt(e.target.value, 10)
    )}>
                      ${[25, 50, 100, 250].map((e) => d`
                        <option value=${e} ?selected=${this.activityLimit === e}>
                          ${e} entries
                        </option>
                      `)}
                    </select>
                  </fieldset>
                  <button class="action" @click=${() => this.clearSavedFilters()}>
                    Reset list filters
                  </button>
                </div>
              ` : ""}
            </div>
          </header>
          <section class="section">${this.loading ? d`
            <div class="loader" role="status" aria-live="polite">
              Loading ${this.page}...
            </div>
          ` : this.renderPage()}</section>
          <div class="terminal ${this.activityOpen ? "" : "collapsed"}">
            <div class="terminal-header" role="button" tabindex="0"
              aria-expanded=${this.activityOpen ? "true" : "false"}
              aria-label=${this.activityOpen ? "Collapse notifications" : "Expand notifications"}
              @click=${() => this.showActivity()}
              @keydown=${(e) => {
      (e.key === "Enter" || e.key === " ") && (e.preventDefault(), this.showActivity());
    }}>
              <span class="terminal-dot ${this.error ? "error" : this.status ? "success" : ""} ${this.activityActive ? "" : "inactive"}"></span>
              <span class="terminal-title">Notifications</span>
              <span
                class="terminal-message ${this.error ? "error" : ""}"
                role="status"
                aria-live="polite"
              >${this.error || this.status || this.activityLog[this.activityLog.length - 1]?.message || "No recent activity."}</span>
              ${this.activityLog.length ? d`<span class="terminal-count" title="Recorded notifications">${this.activityLog.length}</span>` : ""}
              ${this.activityOpen ? d`
                <button @click=${(e) => {
      e.stopPropagation(), this.clearActivity();
    }}
                  @keydown=${(e) => e.stopPropagation()}
                  ?disabled=${!this.activityLog.length}>Clear</button>
              ` : ""}
              <span class="terminal-toggle" aria-hidden="true">
                ${this.activityOpen ? v("chevronDown") : v("chevronUp")}
              </span>
            </div>
            <div class="terminal-body">
              ${this.activityLog.length ? [...this.activityLog].reverse().map((e) => d`
                  <div class="terminal-row">
                    <time>${new Date(e.at).toLocaleTimeString()}</time>
                    <span class=${e.level === "error" ? "error" : e.level === "success" ? "success" : "info"}>
                      ${e.level}
                    </span>
                    <span>${e.message}</span>
                  </div>
                `) : d`<span class="muted">No notifications recorded yet.</span>`}
            </div>
          </div>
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
customElements.define("windows-tweaks-app", ne);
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
