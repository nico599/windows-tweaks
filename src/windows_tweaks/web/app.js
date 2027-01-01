// node_modules/@lit/reactive-element/css-tag.js
var U = globalThis, H = U.ShadowRoot && (U.ShadyCSS === void 0 || U.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, L = /* @__PURE__ */ Symbol(), X = /* @__PURE__ */ new WeakMap(), k = class {
  constructor(e, t, i) {
    if (this._$cssResult$ = !0, i !== L) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
    this.cssText = e, this.t = t;
  }
  get styleSheet() {
    let e = this.o, t = this.t;
    if (H && e === void 0) {
      let i = t !== void 0 && t.length === 1;
      i && (e = X.get(t)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), i && X.set(t, e));
    }
    return e;
  }
  toString() {
    return this.cssText;
  }
}, ee = (r) => new k(typeof r == "string" ? r : r + "", void 0, L), j = (r, ...e) => {
  let t = r.length === 1 ? r[0] : e.reduce((i, s, a) => i + ((o) => {
    if (o._$cssResult$ === !0) return o.cssText;
    if (typeof o == "number") return o;
    throw Error("Value passed to 'css' function must be a 'css' function result: " + o + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
  })(s) + r[a + 1], r[0]);
  return new k(t, r, L);
}, te = (r, e) => {
  if (H) r.adoptedStyleSheets = e.map((t) => t instanceof CSSStyleSheet ? t : t.styleSheet);
  else for (let t of e) {
    let i = document.createElement("style"), s = U.litNonce;
    s !== void 0 && i.setAttribute("nonce", s), i.textContent = t.cssText, r.appendChild(i);
  }
}, D = H ? (r) => r : (r) => r instanceof CSSStyleSheet ? ((e) => {
  let t = "";
  for (let i of e.cssRules) t += i.cssText;
  return ee(t);
})(r) : r;

// node_modules/@lit/reactive-element/reactive-element.js
var { is: be, defineProperty: $e, getOwnPropertyDescriptor: ye, getOwnPropertyNames: xe, getOwnPropertySymbols: _e, getPrototypeOf: we } = Object, T = globalThis, se = T.trustedTypes, Ae = se ? se.emptyScript : "", Se = T.reactiveElementPolyfillSupport, E = (r, e) => r, I = { toAttribute(r, e) {
  switch (e) {
    case Boolean:
      r = r ? Ae : null;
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
} }, re = (r, e) => !be(r, e), ie = { attribute: !0, type: String, converter: I, reflect: !1, useDefault: !1, hasChanged: re };
Symbol.metadata ??= /* @__PURE__ */ Symbol("metadata"), T.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var m = class extends HTMLElement {
  static addInitializer(e) {
    this._$Ei(), (this.l ??= []).push(e);
  }
  static get observedAttributes() {
    return this.finalize(), this._$Eh && [...this._$Eh.keys()];
  }
  static createProperty(e, t = ie) {
    if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
      let i = /* @__PURE__ */ Symbol(), s = this.getPropertyDescriptor(e, i, t);
      s !== void 0 && $e(this.prototype, e, s);
    }
  }
  static getPropertyDescriptor(e, t, i) {
    let { get: s, set: a } = ye(this.prototype, e) ?? { get() {
      return this[t];
    }, set(o) {
      this[t] = o;
    } };
    return { get: s, set(o) {
      let h = s?.call(this);
      a?.call(this, o), this.requestUpdate(e, h, i);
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
      let t = this.properties, i = [...xe(t), ..._e(t)];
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
      for (let s of i) t.unshift(D(s));
    } else e !== void 0 && t.push(D(e));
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
  attributeChangedCallback(e, t, i) {
    this._$AK(e, i);
  }
  _$ET(e, t) {
    let i = this.constructor.elementProperties.get(e), s = this.constructor._$Eu(e, i);
    if (s !== void 0 && i.reflect === !0) {
      let a = (i.converter?.toAttribute !== void 0 ? i.converter : I).toAttribute(t, i.type);
      this._$Em = e, a == null ? this.removeAttribute(s) : this.setAttribute(s, a), this._$Em = null;
    }
  }
  _$AK(e, t) {
    let i = this.constructor, s = i._$Eh.get(e);
    if (s !== void 0 && this._$Em !== s) {
      let a = i.getPropertyOptions(s), o = typeof a.converter == "function" ? { fromAttribute: a.converter } : a.converter?.fromAttribute !== void 0 ? a.converter : I;
      this._$Em = s;
      let h = o.fromAttribute(t, a.type);
      this[s] = h ?? this._$Ej?.get(s) ?? h, this._$Em = null;
    }
  }
  requestUpdate(e, t, i, s = !1, a) {
    if (e !== void 0) {
      let o = this.constructor;
      if (s === !1 && (a = this[e]), i ??= o.getPropertyOptions(e), !((i.hasChanged ?? re)(a, t) || i.useDefault && i.reflect && a === this._$Ej?.get(e) && !this.hasAttribute(o._$Eu(e, i)))) return;
      this.C(e, t, i);
    }
    this.isUpdatePending === !1 && (this._$ES = this._$EP());
  }
  C(e, t, { useDefault: i, reflect: s, wrapped: a }, o) {
    i && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, o ?? t ?? this[e]), a !== !0 || o !== void 0) || (this._$AL.has(e) || (this.hasUpdated || i || (t = void 0), this._$AL.set(e, t)), s === !0 && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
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
        for (let [s, a] of this._$Ep) this[s] = a;
        this._$Ep = void 0;
      }
      let i = this.constructor.elementProperties;
      if (i.size > 0) for (let [s, a] of i) {
        let { wrapped: o } = a, h = this[s];
        o !== !0 || this._$AL.has(s) || h === void 0 || this.C(s, void 0, a, h);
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
m.elementStyles = [], m.shadowRootOptions = { mode: "open" }, m[E("elementProperties")] = /* @__PURE__ */ new Map(), m[E("finalized")] = /* @__PURE__ */ new Map(), Se?.({ ReactiveElement: m }), (T.reactiveElementVersions ??= []).push("2.1.2");

// node_modules/lit-html/lit-html.js
var Y = globalThis, ae = (r) => r, z = Y.trustedTypes, ne = z ? z.createPolicy("lit-html", { createHTML: (r) => r }) : void 0, he = "$lit$", b = `lit$${Math.random().toFixed(9).slice(2)}$`, ue = "?" + b, ke = `<${ue}>`, _ = document, M = () => _.createComment(""), R = (r) => r === null || typeof r != "object" && typeof r != "function", Z = Array.isArray, Ee = (r) => Z(r) || typeof r?.[Symbol.iterator] == "function", V = `[ 	
\f\r]`, C = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, oe = /-->/g, le = />/g, y = RegExp(`>|${V}(?:([^\\s"'>=/]+)(${V}*=${V}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`, "g"), de = /'/g, ce = /"/g, ge = /^(?:script|style|textarea|title)$/i, Q = (r) => (e, ...t) => ({ _$litType$: r, strings: e, values: t }), c = Q(1), g = Q(2), ze = Q(3), w = /* @__PURE__ */ Symbol.for("lit-noChange"), u = /* @__PURE__ */ Symbol.for("lit-nothing"), pe = /* @__PURE__ */ new WeakMap(), x = _.createTreeWalker(_, 129);
function fe(r, e) {
  if (!Z(r) || !r.hasOwnProperty("raw")) throw Error("invalid template strings array");
  return ne !== void 0 ? ne.createHTML(e) : e;
}
var Ce = (r, e) => {
  let t = r.length - 1, i = [], s, a = e === 2 ? "<svg>" : e === 3 ? "<math>" : "", o = C;
  for (let h = 0; h < t; h++) {
    let d = r[h], n, l, p = -1, f = 0;
    for (; f < d.length && (o.lastIndex = f, l = o.exec(d), l !== null); ) f = o.lastIndex, o === C ? l[1] === "!--" ? o = oe : l[1] !== void 0 ? o = le : l[2] !== void 0 ? (ge.test(l[2]) && (s = RegExp("</" + l[2], "g")), o = y) : l[3] !== void 0 && (o = y) : o === y ? l[0] === ">" ? (o = s ?? C, p = -1) : l[1] === void 0 ? p = -2 : (p = o.lastIndex - l[2].length, n = l[1], o = l[3] === void 0 ? y : l[3] === '"' ? ce : de) : o === ce || o === de ? o = y : o === oe || o === le ? o = C : (o = y, s = void 0);
    let v = o === y && r[h + 1].startsWith("/>") ? " " : "";
    a += o === C ? d + ke : p >= 0 ? (i.push(n), d.slice(0, p) + he + d.slice(p) + b + v) : d + b + (p === -2 ? h : v);
  }
  return [fe(r, a + (r[t] || "<?>") + (e === 2 ? "</svg>" : e === 3 ? "</math>" : "")), i];
}, O = class r {
  constructor({ strings: e, _$litType$: t }, i) {
    let s;
    this.parts = [];
    let a = 0, o = 0, h = e.length - 1, d = this.parts, [n, l] = Ce(e, t);
    if (this.el = r.createElement(n, i), x.currentNode = this.el.content, t === 2 || t === 3) {
      let p = this.el.content.firstChild;
      p.replaceWith(...p.childNodes);
    }
    for (; (s = x.nextNode()) !== null && d.length < h; ) {
      if (s.nodeType === 1) {
        if (s.hasAttributes()) for (let p of s.getAttributeNames()) if (p.endsWith(he)) {
          let f = l[o++], v = s.getAttribute(p).split(b), N = /([.?@])?(.*)/.exec(f);
          d.push({ type: 1, index: a, name: N[2], strings: v, ctor: N[1] === "." ? W : N[1] === "?" ? q : N[1] === "@" ? J : S }), s.removeAttribute(p);
        } else p.startsWith(b) && (d.push({ type: 6, index: a }), s.removeAttribute(p));
        if (ge.test(s.tagName)) {
          let p = s.textContent.split(b), f = p.length - 1;
          if (f > 0) {
            s.textContent = z ? z.emptyScript : "";
            for (let v = 0; v < f; v++) s.append(p[v], M()), x.nextNode(), d.push({ type: 2, index: ++a });
            s.append(p[f], M());
          }
        }
      } else if (s.nodeType === 8) if (s.data === ue) d.push({ type: 2, index: a });
      else {
        let p = -1;
        for (; (p = s.data.indexOf(b, p + 1)) !== -1; ) d.push({ type: 7, index: a }), p += b.length - 1;
      }
      a++;
    }
  }
  static createElement(e, t) {
    let i = _.createElement("template");
    return i.innerHTML = e, i;
  }
};
function A(r, e, t = r, i) {
  if (e === w) return e;
  let s = i !== void 0 ? t._$Co?.[i] : t._$Cl, a = R(e) ? void 0 : e._$litDirective$;
  return s?.constructor !== a && (s?._$AO?.(!1), a === void 0 ? s = void 0 : (s = new a(r), s._$AT(r, t, i)), i !== void 0 ? (t._$Co ??= [])[i] = s : t._$Cl = s), s !== void 0 && (e = A(r, s._$AS(r, e.values), s, i)), e;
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
    let { el: { content: t }, parts: i } = this._$AD, s = (e?.creationScope ?? _).importNode(t, !0);
    x.currentNode = s;
    let a = x.nextNode(), o = 0, h = 0, d = i[0];
    for (; d !== void 0; ) {
      if (o === d.index) {
        let n;
        d.type === 2 ? n = new P(a, a.nextSibling, this, e) : d.type === 1 ? n = new d.ctor(a, d.name, d.strings, this, e) : d.type === 6 && (n = new K(a, this, e)), this._$AV.push(n), d = i[++h];
      }
      o !== d?.index && (a = x.nextNode(), o++);
    }
    return x.currentNode = _, s;
  }
  p(e) {
    let t = 0;
    for (let i of this._$AV) i !== void 0 && (i.strings !== void 0 ? (i._$AI(e, i, t), t += i.strings.length - 2) : i._$AI(e[t])), t++;
  }
}, P = class r {
  get _$AU() {
    return this._$AM?._$AU ?? this._$Cv;
  }
  constructor(e, t, i, s) {
    this.type = 2, this._$AH = u, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = i, this.options = s, this._$Cv = s?.isConnected ?? !0;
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
    let { values: t, _$litType$: i } = e, s = typeof i == "number" ? this._$AC(e) : (i.el === void 0 && (i.el = O.createElement(fe(i.h, i.h[0]), this.options)), i);
    if (this._$AH?._$AD === s) this._$AH.p(t);
    else {
      let a = new B(s, this), o = a.u(this.options);
      a.p(t), this.T(o), this._$AH = a;
    }
  }
  _$AC(e) {
    let t = pe.get(e.strings);
    return t === void 0 && pe.set(e.strings, t = new O(e)), t;
  }
  k(e) {
    Z(this._$AH) || (this._$AH = [], this._$AR());
    let t = this._$AH, i, s = 0;
    for (let a of e) s === t.length ? t.push(i = new r(this.O(M()), this.O(M()), this, this.options)) : i = t[s], i._$AI(a), s++;
    s < t.length && (this._$AR(i && i._$AB.nextSibling, s), t.length = s);
  }
  _$AR(e = this._$AA.nextSibling, t) {
    for (this._$AP?.(!1, !0, t); e !== this._$AB; ) {
      let i = ae(e).nextSibling;
      ae(e).remove(), e = i;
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
  constructor(e, t, i, s, a) {
    this.type = 1, this._$AH = u, this._$AN = void 0, this.element = e, this.name = t, this._$AM = s, this.options = a, i.length > 2 || i[0] !== "" || i[1] !== "" ? (this._$AH = Array(i.length - 1).fill(new String()), this.strings = i) : this._$AH = u;
  }
  _$AI(e, t = this, i, s) {
    let a = this.strings, o = !1;
    if (a === void 0) e = A(this, e, t, 0), o = !R(e) || e !== this._$AH && e !== w, o && (this._$AH = e);
    else {
      let h = e, d, n;
      for (e = a[0], d = 0; d < a.length - 1; d++) n = A(this, h[i + d], t, d), n === w && (n = this._$AH[d]), o ||= !R(n) || n !== this._$AH[d], n === u ? e = u : e !== u && (e += (n ?? "") + a[d + 1]), this._$AH[d] = n;
    }
    o && !s && this.j(e);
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
}, q = class extends S {
  constructor() {
    super(...arguments), this.type = 4;
  }
  j(e) {
    this.element.toggleAttribute(this.name, !!e && e !== u);
  }
}, J = class extends S {
  constructor(e, t, i, s, a) {
    super(e, t, i, s, a), this.type = 5;
  }
  _$AI(e, t = this) {
    if ((e = A(this, e, t, 0) ?? u) === w) return;
    let i = this._$AH, s = e === u && i !== u || e.capture !== i.capture || e.once !== i.once || e.passive !== i.passive, a = e !== u && (i === u || s);
    s && this.element.removeEventListener(this.name, this, i), a && this.element.addEventListener(this.name, this, e), this._$AH = e;
  }
  handleEvent(e) {
    typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
  }
}, K = class {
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
var Me = Y.litHtmlPolyfillSupport;
Me?.(O, P), (Y.litHtmlVersions ??= []).push("3.3.3");
var me = (r, e, t) => {
  let i = t?.renderBefore ?? e, s = i._$litPart$;
  if (s === void 0) {
    let a = t?.renderBefore ?? null;
    i._$litPart$ = s = new P(e.insertBefore(M(), a), a, void 0, t ?? {});
  }
  return s._$AI(r), s;
};

// node_modules/lit-element/lit-element.js
var F = globalThis, $ = class extends m {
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
$._$litElement$ = !0, $.finalized = !0, F.litElementHydrateSupport?.({ LitElement: $ });
var Re = F.litElementPolyfillSupport;
Re?.({ LitElement: $ });
(F.litElementVersions ??= []).push("4.2.2");

// src/app.js
var Oe = [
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
], Pe = {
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
function ve(r) {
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
    backup: g`<path d="M4 8a8 8 0 1 1 1 9"/><path d="M4 4v5h5"/><path d="M12 8v5l3 2"/>`,
    audit: g`<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m7 8 1 1 2-3M12 8h5M7 14l1 1 2-3M12 14h5M7 19h10"/>`,
    about: g`<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><circle cx="12" cy="7" r=".8" fill="currentColor"/>`
  };
  return g`<svg viewBox="0 0 24 24" aria-hidden="true">${e[r] || e.about}</svg>`;
}
var G = class extends $ {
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
    super(), this.page = "Overview", this.data = null, this.loading = !0, this.error = "", this.status = "", this.selected = /* @__PURE__ */ new Set(), this.bulkOption = "", this.serviceQuery = "", this.serviceState = "", this.palette = null, this.handleKey = (e) => {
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
      this.data = await window.pywebview.api.load_page(e), e === "Registry" && (this.selected = new Set(
        (this.data.results || []).flatMap(
          (t) => t.selected_for_apply ? (t.values || []).map((i) => `${t.id}\0${i.name}`) : []
        )
      )), this.status = `Loaded ${e}.`;
    } catch (t) {
      this.error = String(t), this.status = `${e} failed.`;
    } finally {
      this.loading = !1;
    }
  }
  async perform(e, t = {}) {
    try {
      this.loading = !0, this.error = "";
      let i = await window.pywebview.api.perform(e, t);
      return this.status = i.message || "Operation complete.", await this.load(this.page), i;
    } catch (i) {
      return this.error = String(i), this.status = "Operation failed.", null;
    } finally {
      this.loading = !1;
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
    return c`<nav>${Oe.map((t) => {
      let i = t.group !== e ? c`<div class="nav-group">${t.group}</div>` : "";
      return e = t.group, c`
        ${i}
        <button
          class=${this.page === t.name ? "active" : ""}
          aria-current=${this.page === t.name ? "page" : "false"}
          @click=${() => this.load(t.name)}
        >${ve(t.icon)}<span>${t.name}</span></button>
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
    return c`<div class="overview-grid">${e.map(([t, i, s]) => c`
      <article class="card"><h3>${t}</h3><p class="muted">${i}</p><p>${s}</p>
        <button class="action" @click=${() => this.load(t)}>Open ${t}</button>
      </article>
    `)}</div>`;
  }
  renderSetup() {
    let e = this.data?.preferences || {};
    return c`
      <div class="setup-list">
        ${Object.entries(e).map(([t, i]) => c`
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
      (n) => (n.values || []).map((l) => ({
        key: `${n.id}\0${l.name}`,
        item: n,
        value: l
      }))
    ), i = t.filter((n) => this.selected.has(n.key)), s = i.length ? (i[0].value.options || []).filter(
      (n) => i.every(
        (l) => (l.value.options || []).some(
          (p) => JSON.stringify(p.value) === JSON.stringify(n.value)
        )
      )
    ) : [], a = [...new Set(i.map((n) => n.item.id))], o = (n, l) => {
      let p = new Set(this.selected);
      for (let f of t)
        f.item.id === n.id && (l ? p.add(f.key) : p.delete(f.key));
      this.selected = p, this.bulkOption = "", this.perform("registry_selection", { ids: [n.id], selected: l });
    }, h = (n) => {
      this.selected = n ? new Set(t.map((l) => l.key)) : /* @__PURE__ */ new Set(), this.bulkOption = "", this.perform("registry_selection", {
        ids: [...new Set(t.map((l) => l.item.id))],
        selected: n
      });
    }, d = (n, l) => {
      this.perform("set_registry_values", {
        values: [{
          tweak_id: n.item.id,
          name: n.value.name,
          value: l
        }]
      });
    };
    return c`
      <div class="toolbar">
        <button class="action" @click=${() => this.load("Registry")}>Refresh</button>
        ${i.length ? c`
          <span class="muted">${a.length} tweak${a.length === 1 ? "" : "s"} selected</span>
          <select ?disabled=${!s.length}
            @change=${(n) => {
      this.bulkOption = n.target.value, this.requestUpdate();
    }}>
            <option value="">Choose common option</option>
            ${s.map((n) => c`
              <option value=${JSON.stringify(n.value)}>${n.label}</option>
            `)}
          </select>
          <button class="action" ?disabled=${!this.bulkOption} @click=${() => this.perform(
      "set_registry_values",
      {
        values: i.map((n) => ({
          tweak_id: n.item.id,
          name: n.value.name,
          value: JSON.parse(this.bulkOption)
        }))
      }
    )}>Apply option</button>
        ` : ""}
        <span class="spacer"></span>
        <button class="action primary" ?disabled=${!a.length} @click=${() => this.openPalette(
      "Apply selected registry changes",
      e.filter((n) => a.includes(n.id)).map((n) => `${n.id}: ${n.status}`).join(`
`),
      "apply_registry",
      { ids: a }
    )}>Review selected</button>
      </div>
      <table><thead><tr>
        <th><input type="checkbox"
          .checked=${t.length > 0 && this.selected.size === t.length}
          aria-label="Apply all registry tweaks"
          @change=${(n) => h(n.target.checked)}> Apply</th>
        <th>Tweak</th><th>Value</th><th>Current</th><th>Configured</th><th>Option</th><th>Status</th>
      </tr></thead>
        <tbody>${t.map((n) => c`
          <tr class=${this.selected.has(n.key) ? "selected" : ""}>
            <td><input type="checkbox" .checked=${this.selected.has(n.key)}
              aria-label=${`Include ${n.item.id} in apply plan`}
              @change=${(l) => o(n.item, l.target.checked)}></td>
            <td>${n.item.description || n.item.id}</td><td>${n.value.name || "(Default)"}</td>
            <td>${JSON.stringify(n.value.current)}</td><td>${JSON.stringify(n.value.desired)}</td>
            <td>${n.value.options?.length ? c`
              <select @change=${(l) => d(n, JSON.parse(l.target.value))}>
                ${n.value.options.map((l) => c`
                  <option value=${JSON.stringify(l.value)}
                    ?selected=${JSON.stringify(l.value) === JSON.stringify(n.value.desired)}>
                    ${l.label}
                  </option>
                `)}
              </select>
            ` : c`<span class="muted">—</span>`}</td>
            <td>${n.value.status}</td></tr>
        `)}</tbody>
      </table>`;
  }
  renderApps() {
    return c`<div class="app-grid">${(this.data?.packages || []).map((e) => c`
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
      let a = `${s.display_name || ""} ${s.name || ""} ${s.description || ""}`.toLowerCase();
      return (!t || a.includes(t)) && (!this.serviceState || s.state?.toLowerCase() === this.serviceState);
    });
    return c`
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
      <tbody>${i.map((s) => c`
        <tr><td>${s.display_name || s.name}</td><td>${s.description || "No description reported."}</td>
          <td>${s.start_mode}</td><td>${s.state}${s.delayed_auto ? " \xB7 delayed auto" : ""}</td>
          <td>${(s.dependencies || []).join(", ") || "None"}</td>
          <td><button class="action" @click=${() => this.openPalette(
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
    )}>Details</button></td></tr>
      `)}</tbody></table>`;
  }
  renderStartup() {
    return c`<table><thead><tr><th>Item</th><th>Context</th><th>State</th><th>Source</th><th></th></tr></thead>
      <tbody>${(this.data?.items || []).map((e) => c`
        <tr><td>${e.name}</td><td>${e.target_exists === !1 ? "Broken reference" : "Available"}</td>
          <td>${e.enabled ? "Enabled" : "Disabled"}</td><td>${e.source}</td>
          <td>${e.can_toggle ? c`<button class="action" @click=${() => this.openPalette(
      `${e.enabled ? "Disable" : "Enable"} ${e.name}`,
      `${e.command || ""}
Source: ${e.source}`,
      "startup",
      { id: e.id, enabled: !e.enabled }
    )}>${e.enabled ? "Disable" : "Enable"}</button>` : c`<span class="chip">Read only</span>`}</td></tr>
      `)}</tbody></table>`;
  }
  renderCleanup() {
    let e = this.data?.items || [], t = e.filter((s) => s.supported), i = (s) => this.openPalette(
      `Run ${s.length} cleanup action${s.length === 1 ? "" : "s"}`,
      s.map((a) => `${a.name}
  ${a.description}`).join(`

`) + `

Recent and locked files are excluded.`,
      "cleanup",
      { ids: s.map((a) => a.id) }
    );
    return c`
      <div class="toolbar"><button class="action" @click=${() => this.load("Cleanup")}>Refresh</button>
        <button class="action primary" ?disabled=${!t.length} @click=${() => i(t)}>Run all</button>
        <span>${t.length} compatible categories</span>
      </div>
      <div class="cleanup-grid">${e.map((s) => c`
        <article class="card cleanup-card ${s.supported ? "" : "unavailable"}">
          <span class="cleanup-info" tabindex="0" aria-label=${s.description}>i
            <span class="tooltip">${s.description}</span>
          </span>
          <div class="icon">${ve(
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
    return c`<table><thead><tr><th>Created</th><th>Source</th><th>Values</th><th>Complete</th><th>Path</th></tr></thead>
      <tbody>${e.map((t) => c`<tr><td>${t.created_at}</td><td>${t.source}</td>
        <td>${t.value_count ?? "-"}</td><td>${t.complete ? "yes" : "no"}</td><td class="muted">${t.path}</td></tr>`)}</tbody></table>`;
  }
  renderAudit() {
    return c`<table><thead><tr><th>Time</th><th>Operation</th><th>Result</th><th>Changes</th></tr></thead>
      <tbody>${(this.data?.entries || []).map((e) => c`<tr><td>${e.timestamp}</td><td>${e.operation}</td>
        <td>${e.result}</td><td class="muted">${JSON.stringify(e.changes)}</td></tr>`)}</tbody></table>`;
  }
  renderAbout() {
    return c`<article class="card"><h3>Windows Tweaks</h3>
      <p>Lit Web Components hosted in a native pywebview window, with all Windows operations kept in the Python service layer.</p>
      <p>Nothing is changed until an action is explicitly reviewed and confirmed.</p>
    </article>`;
  }
  renderPage() {
    return this.page === "Overview" ? this.renderOverview() : this.page === "Setup" ? this.renderSetup() : this.page === "Registry" ? this.renderRegistry() : this.page === "Apps" ? this.renderApps() : this.page === "Services" ? this.renderServices() : this.page === "Startup" ? this.renderStartup() : this.page === "Cleanup" ? this.renderCleanup() : this.page === "Registry backups" ? this.renderBackups() : this.page === "Audit log" ? this.renderAudit() : this.renderAbout();
  }
  render() {
    return c`
      <div class="shell">
        <aside>
          <img class="brand-icon" src="./brand-icon.png" alt="">
          <div class="brand">Windows Tweaks</div><div class="preview">DESKTOP PREVIEW</div>
          ${this.renderNavigation()}
        </aside>
        <main>
          <header><div><h1>${this.page}</h1><div class="description">${Pe[this.page]}</div></div></header>
          <div class="status ${this.error ? "error" : ""}">${this.error || this.status || "Ready."}</div>
          <section class="section">${this.loading ? c`<span class="muted">Loading...</span>` : this.renderPage()}</section>
        </main>
      </div>
      ${this.palette ? c`<div class="palette-layer">
        <div class="palette" role="dialog" aria-modal="true">
          <header><h2>${this.palette.title}</h2><kbd>Esc cancel</kbd></header>
          <div class="palette-content">${this.palette.text}</div>
          <div class="actions">
            ${this.palette.action ? c`
              <button class="action" @click=${() => this.cancelPalette()}>Cancel</button>
              <button class="action primary" @click=${() => this.confirmPalette()}>Confirm</button>
            ` : c`
              <button class="action primary" @click=${() => this.cancelPalette()}>Close</button>
            `}
          </div>
        </div>
      </div>` : ""}
    `;
  }
};
customElements.define("windows-tweaks-app", G);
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
