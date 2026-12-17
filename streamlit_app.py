import math
import os
import re

import streamlit as st
from google import genai

st.set_page_config(page_title="TOC Doubt Bot", page_icon="📘")

# ---------- Gemini setup ----------
# Key Streamlit Cloud ke Settings -> Secrets mein GEMINI_API_KEY naam se rakhni hai.
try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception:
    API_KEY = os.environ.get("GEMINI_API_KEY")

try:
    MODEL = st.secrets["GEMINI_MODEL"]
except Exception:
    MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

# ---------- Knowledge base: TOC (RGPV CD-501) solved answers ----------
# Har item = (unit number, text). Naye notes yahin jodo.
NOTES = [
    # Unit 1
    (1, "Mealy to Moore conversion. Har state par aane wali transitions ke outputs dekho. Ek hi output ho to state waisi hi rehti hai. Do alag outputs hon to state ko do copies mein todo (jaise B0 aur B1). Moore machine ka output input se ek symbol lamba hota hai. Moore to Mealy: transition ka output = destination state ka Moore output."),
    (1, "Moore machine for residue mod 3 of binary number. States q0, q1, q2 remainder 0, 1, 2 hain, output wahi remainder. Naya remainder = (2r + b) mod 3. q0: 0->q0, 1->q1. q1: 0->q2, 1->q0. q2: 0->q1, 1->q2."),
    (1, "Mealy machine 2's complement. Input LSB pehle do. Pehle 1 tak (us 1 samet) bits copy karo, uske baad har bit flip karo. q0: 0/0->q0, 1/1->q1. q1: 0/1->q1, 1/0->q1."),
    (1, "Mathematical induction. Basis: P(1) sahi. Hypothesis: P(k) sahi maano. Step: P(k+1) prove karo. Sum of squares 1^2+...+n^2 = n(n+1)(2n+1)/6: n=1 mein 1=1. Step mein k(k+1)(2k+1)/6 + (k+1)^2 = (k+1)(k+2)(2k+3)/6."),
    # Unit 2
    (2, "NFA to DFA subset construction. DFA start state = NFA start state ka set. Har set aur input ke liye NFA transitions ka union lo. Naya set mile to DFA state banao. Jis set mein NFA final state ho wo DFA final hai."),
    (2, "DFA minimization partition method. Pehle unreachable states hatao. States ko final aur non-final mein baanto. Agar kisi input par do states alag groups mein jayen to unhe todo. Jab tak koi group na tute dohrao. Har group ek nayi state hai."),
    (2, "Arden's theorem. Agar P aur Q regular expressions hain aur P mein epsilon nahi hai, to R = Q + RP ka unique solution R = QP* hai. FA se regular expression nikalne ke liye har state ka equation likho aur Arden se solve karo."),
    (2, "Epsilon NFA to NFA. Har state ka epsilon-closure nikalo. Naya delta'(q,a) = epsilon-closure(delta(epsilon-closure(q), a)). Jis state ke closure mein final state ho wo NFA mein final ban jati hai."),
    (2, "Regular expression to NFA. Concatenation: machines ek ke baad ek jodo. Union (+): alag paths. Star (*): loop lagao. (0+1)*(00+11)(0+1)*: q0 loop 0,1; q0-0->q1-0->q2; q0-1->q3-1->q2; q2 loop 0,1; q2 final."),
    (2, "2-way DFA, closure properties of regular languages. 2-way DFA ka head left aur right dono taraf ja sakta hai, par taakat normal DFA jitni hi hai. Regular languages union, concatenation, star, complement, intersection, reversal mein closed hain."),
    # Unit 3
    (3, "Chomsky hierarchy. Type 3 regular grammar = finite automata. Type 2 context-free = pushdown automata (a^n b^n). Type 1 context-sensitive = linear bounded automata (a^n b^n c^n). Type 0 unrestricted = Turing machine."),
    (3, "Chomsky Normal Form CNF. Har production A->BC ya A->a hoti hai. Steps: useless hatao, terminals ke liye naye variables (Ca->a, Cb->b), lambi productions todo. S->AB|a, A->a, B->b pehle se CNF mein hai. Greibach Normal Form: har production A->a alpha (terminal se shuru)."),
    (3, "Ambiguity in grammar. Grammar ambiguous hai agar ek string ke do ya zyada parse trees hon. Hatane ke tareeke: precedence aur associativity ke hisaab se grammar likhna. E->E+E|E*E|id ambiguous hai, theek karke E->E+T|T, T->T*F|F, F->id."),
    (3, "Simplification of CFG. Teen steps: epsilon productions hatao (nullable variables), unit productions hatao, useless symbols hatao (jo terminal na banayein ya S se reach na hon)."),
    (3, "CFG for a^n b^m c^m d^2n n>=0 m>0. S -> aSdd | M, M -> bMc | bc."),
    (3, "Derivation tree parse tree. Root start symbol, internal nodes variables, leaves left to right string. S->aSb|ab, string aabb: S => aSb => aabb."),
    # Unit 4
    (4, "PDA for 0^n 1^n or a^n b^n. Har 0 par stack mein 0 push, har 1 par ek 0 pop. Input khatam par stack mein sirf Z0 ho to accept. delta(q0,0,Z0)=(q0,0Z0), delta(q0,0,0)=(q0,00), delta(q0,1,0)=(q1,e), delta(q1,1,0)=(q1,e), delta(q1,e,Z0)=(q2,Z0)."),
    (4, "PDA for ww^R palindrome. Pehle aadha string push karo, beech nondeterministically guess karo, phir har symbol stack top se match karke pop karo. delta(q0,a,a)={(q0,aa),(q1,e)} nondeterministic hai. wcw^R mein c beech batata hai to deterministic hai."),
    (4, "CFG to PDA conversion. Ek hi state q. Har variable A ke liye delta(q,e,A) = (q, alpha) har production A->alpha ke liye. Har terminal a ke liye delta(q,a,a) = (q,e). Accept by empty stack. Grammar S->aABB|aAA, A->aBB|a, B->bBB|A: delta(q,e,S)={(q,aABB),(q,aAA)}, delta(q,e,A)={(q,aBB),(q,a)}, delta(q,e,B)={(q,bBB),(q,A)}. C start se reach nahi hota, useless hai."),
    (4, "PDA to CFG. Variables [p X q] = state p se q tak jane mein stack top X pop ho. S -> [q0 Z0 p] har p ke liye. delta(p,a,X)=(r,e) se [p X r]->a. delta(p,a,X)=(r,Y1...Yk) se [p X rk]->a[r Y1 r1]...[r(k-1) Yk rk]."),
    (4, "Petri net model. Bipartite graph: places (circles), transitions (bars), arcs, tokens. Transition enabled jab har input place mein token ho. Fire hone par input se token hatte hain, output mein jode jate hain. Concurrency aur synchronization model karne ke liye."),
    # Unit 5
    (5, "Turing machine for even number of 0s. q0 = even, q1 = odd. 0 par state badlo, 1 par wahi. Blank par q0 mein ho to accept. delta(q0,0)=(q1,0,R), delta(q0,1)=(q0,1,R), delta(q1,0)=(q0,0,R), delta(q1,1)=(q1,1,R), delta(q0,B)=(qf,B,R)."),
    (5, "Turing machine for 0^n 1^n 2^n. Har round mein ek 0 ko X, ek 1 ko Y, ek 2 ko Z mark karo, wapas left ke X tak aao. Saare 0 mark ho jayein to check karo ki sirf Y aur Z bache hain, phir blank par accept."),
    (5, "Turing machine 2's complement. Right end tak jao, left aate hue pehle 1 tak bits waise hi, us 1 ke baad ke saare bits flip karo. 00000 ka output 00000 hota hai."),
    (5, "Halting problem undecidable. Maan lo decider H hai. Machine D banao: H(M,M) halt kahe to D loop kare, na kahe to D halt kare. D ko D par chalao to contradiction. To halting problem undecidable hai."),
    (5, "P, NP, NP-complete. P = polynomial time mein solve. NP = polynomial time mein verify. P subset NP. NP-complete = NP mein hai aur NP ki har problem usme reduce ho. SAT pehli NP-complete problem hai (Cook-Levin)."),
    (5, "Post Correspondence Problem PCP. Pairs (0,01),(100,001),(110,10): start pair 1, top 0 bottom 01. Pair 3 lagao: top 0110, bottom 0110 barabar. To solution hai, sequence 1,3."),
    (5, "Recursive vs recursively enumerable, closure, Church's thesis. Recursive: TM har input par ruke. RE: TM accept kare par reject par loop kar sakti hai. Recursive languages union, intersection, complement mein closed hain. Church's thesis: jo computable hai wo TM se compute hota hai."),
    (5, "Universal Turing machine, variations of TM. Universal TM kisi bhi TM ka code aur input leke use simulate karti hai. Variations: multi-tape, nondeterministic, two-way tape, multi-head, sab standard TM jitni taakat wale."),
]


# ---------- Halka keyword search (Chroma ki jagah, koi extra library nahi) ----------
def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


DOC_LISTS = [tokenize(text) for _, text in NOTES]
DOC_TOKENS = [set(toks) for toks in DOC_LISTS]
DOC_BIGRAMS = [set(zip(toks, toks[1:])) for toks in DOC_LISTS]
N = len(NOTES)
DF = {}
for toks in DOC_TOKENS:
    for t in toks:
        DF[t] = DF.get(t, 0) + 1
# Jo shabd 35% se zyada notes mein hain (hai, ka, to...) wo search ke kaam ke nahi
IDF = {t: math.log(1 + N / df) for t, df in DF.items() if df <= 0.35 * N}


def search(question, unit, k=3):
    q_list = tokenize(question)
    q_tokens = {t for t in q_list if len(t) > 1}
    q_bigrams = set(zip(q_list, q_list[1:]))
    scored = []
    for i, (u, text) in enumerate(NOTES):
        if unit != "All units" and u != int(unit.split()[-1]):
            continue
        score = sum(IDF.get(t, 0) for t in q_tokens if t in DOC_TOKENS[i])
        if score > 0:
            # Ek saath aaye shabd (jaise "cfg to pda") ko extra number
            score += 1.5 * len(q_bigrams & DOC_BIGRAMS[i])
            scored.append((score, text))
    scored.sort(reverse=True)
    return [text for _, text in scored[:k]]


def answer(question, unit):
    if not API_KEY:
        return "App mein GEMINI_API_KEY set nahi hai. Settings -> Secrets mein daalo."

    hits = search(question, unit)
    notes_text = "\n\n".join(hits) if hits else "(Is doubt ke liye koi matching note nahi mila)"

    prompt = f"""Tum ek TOC (Theory of Computation) ke teacher ho, RGPV B.Tech 5th semester ke students ke liye.
TOC mein ye aata hai: automata (DFA, NFA, Moore, Mealy), regular expressions, grammars (CFG, CNF, GNF),
PDA, Turing machine, decidability, halting problem, P aur NP.

Niyam:
1. Agar sawal TOC (ya formal languages aur automata) se related hai, to hamesha jawab do.
   Neeche diye "Notes" mein relevant jankari ho to use pehle use karo. Notes mein na ho to
   apne TOC ke gyan se jawab do.
2. Simple Hinglish mein, step-by-step samjhao. Numerical ho to steps aur chhota example do.
3. Agar sawal TOC se bilkul related nahi hai (jaise general knowledge ya koi aur subject), to politely
   bolo: "Main sirf TOC ke sawalon ka jawab deta hoon."
4. Pakka nahi ho to andaza mat lagao, bolo ki ek baar apni textbook ya teacher se check kar lo.

Notes:
{notes_text}

Student ka sawal: {question}"""

    try:
        gem = genai.Client(api_key=API_KEY)
        r = gem.models.generate_content(model=MODEL, contents=prompt)
        return r.text
    except Exception as e:
        msg = str(e)
        if "429" in msg:
            return "Aaj ki free limit khatam ho gayi hai, thodi der baad try karo."
        if "404" in msg:
            return "Model ka naam purana ho gaya hai. Secrets mein GEMINI_MODEL naya naam daalo."
        safe = msg.replace(API_KEY, "***") if API_KEY else msg
        return f"Kuch gadbad ho gayi. Ye error yahan paste kar do:\n\n`{type(e).__name__}: {safe[:400]}`"


st.title("📘 TOC Doubt Bot (RGPV CD-501)")
st.caption("TOC ka koi bhi doubt poochho. Mere notes aur PYQ solved answers pehle use hote hain.")

unit = st.selectbox("Unit chuno", ["All units", "Unit 1", "Unit 2", "Unit 3", "Unit 4", "Unit 5"])
question = st.text_area("Apna doubt likho", placeholder="CFG to PDA kaise karte hain?")

if st.button("Jawab do"):
    if not question.strip():
        st.warning("Pehle doubt likho.")
    else:
        with st.spinner("Soch raha hoon..."):
            st.markdown(answer(question, unit))
