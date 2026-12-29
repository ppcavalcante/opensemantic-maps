// csharp-map slice 2, S23 (C28 (8), C4, C76): each construct as marked; a bare `null` gives no
// pointer point (s23-propagator.cs holds the extension method's half).
using System;

// ruleid: poi-csharp-sink-reflection--csharp-unsafe
unsafe class Constructs
{
    // ruleid: poi-csharp-sink-reflection--csharp-pointer
    int* field;
    // ruleid: poi-csharp-sink-reflection--csharp-fixed
    fixed byte buffer[16];
    // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
    delegate*<int, void> callback;

    // ruleid: poi-csharp-sink-reflection--csharp-pointer
    void M(string s, string x, int* q, dynamic dy, object nul)
    {
        // ruleid: poi-csharp-sink-reflection--csharp-unsafe
        unsafe { }
        // ruleid: poi-csharp-sink-reflection--csharp-fixed, poi-csharp-sink-reflection--csharp-pointer
        fixed (byte* p = buffer) { }
        // ruleid: poi-csharp-sink-reflection--csharp-stackalloc
        Span<int> st = stackalloc int[4];
        // ruleid: poi-csharp-sink-reflection--csharp-stackalloc
        Span<int> st2 = stackalloc[] { 1, 2 };
        // ruleid: poi-csharp-sink-reflection--csharp-stackalloc
        Span<int> st3 = stackalloc int[] { 1, 2 };
        // ruleid: poi-csharp-sink-reflection--csharp-stackalloc
        Span<int> st4 = k > 0 ? stackalloc int[k * (2 + 1)] : stackalloc int[1];
        // ruleid: poi-csharp-sink-reflection--csharp-stackalloc
        V2(stackalloc byte[16]);
        // an array creation is no stackalloc (review round 3 cause A; adversarial a10-stack.cs)
        // ok: poi-csharp-sink-reflection--csharp-stackalloc
        var na = new int[3];
        // ok: poi-csharp-sink-reflection--csharp-stackalloc
        byte[] nb = new byte[k];
        // ok: poi-csharp-sink-reflection--csharp-stackalloc
        var nc = new string[2][];
        // ok: poi-csharp-sink-reflection--csharp-stackalloc
        var nd = new int[] { 1, 2 };
        // ok: poi-csharp-sink-reflection--csharp-stackalloc
        var ne = new[] { 1, 2 };
        // ok: poi-csharp-sink-reflection--csharp-stackalloc
        object[] nf = new object[k + 1];
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        int* r = null;
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        var d = *q;
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        int k = 0; int* kp = &k;
        // ok: poi-csharp-sink-reflection--csharp-pointer
        object o = null;
        // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
        delegate*<int, void> f = null;
        // ruleid: poi-csharp-sink-reflection--csharp-dynamic
        dynamic dd = s;
        // ruleid: poi-csharp-sink-reflection--csharp-dynamic
        dy.Run();
        // ruleid: poi-csharp-sink-reflection--csharp-____arglist
        V(__arglist(s, x));
        // ruleid: poi-csharp-sink-reflection--csharp-____makeref
        var tr = __makeref(k);
        // ruleid: poi-csharp-sink-reflection--csharp-____reftype
        var tt = __reftype(tr);
        // ruleid: poi-csharp-sink-reflection--csharp-____refvalue
        var tv = __refvalue(tr, int);
    }

    // ruleid: poi-csharp-sink-reflection--csharp-____arglist
    void V(__arglist) { }
}

// slice 2 review item 9 (adversarial repro d3.cs): function pointers with a calling convention,
// with and without modifiers, and pointer member access; each keeps its enclosing context
// ruleid: poi-csharp-sink-reflection--csharp-unsafe
public static unsafe class Native
{
    // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
    private static delegate* unmanaged[Cdecl]<int, void> s_cb;  // L1
    // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
    delegate* unmanaged<int, void> s_cb2;  // L2

    public struct Point { public int X; }

    // ruleid: poi-csharp-sink-reflection--csharp-pointer
    public static int Move(Point* pt, int[] a, int i, int b)
    {
        // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
        delegate* unmanaged[Stdcall, SuppressGCTransition]<int, int> f = null;  // L3
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        pt->X = 1;  // L4
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        var y = pt -> X;  // L5
        // ok: poi-csharp-sink-reflection--csharp-function__pointer
        var c = a[i]<b;
        // ok: poi-csharp-sink-reflection--csharp-pointer
        var z = a.Length;
        return 0;
    }
}

// pointer member access on any receiver, a function-pointer cast, and pointer types in a cast,
// `sizeof` and a return type (review round 2 item 12; adversarial repro f6-constructs.cs)
// ruleid: poi-csharp-sink-reflection--csharp-unsafe
unsafe class F6
{
    struct Pt { public int X; }

    // ruleid: poi-csharp-sink-reflection--csharp-pointer
    void M(Pt*[] arr, Pt** pp, IntPtr vtbl, int[] a, int n, Foo f)
    {
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        arr[0]->X = 4;
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        (arr[1] + 1)->X = 3;
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        var y = Get()->X;
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        var z = this.Get()->X;
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        var w = (*pp)->X;
        // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
        var r = ((delegate* unmanaged[Stdcall]<IntPtr, int>)vtbl)(IntPtr.Zero);
        // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
        var g = (delegate* managed<int>)vtbl;
        // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
        var r2 = ((delegate* unmanaged[Stdcall]<IntPtr, int>)Marshal.ReadIntPtr(vtbl, 8))(IntPtr.Zero);
        // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
        var r3 = ((delegate*<int, void>)a[n])(1);
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        var bp = (byte*)vtbl;
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        int sz = sizeof(int*);
        // ok: poi-csharp-sink-reflection--csharp-pointer
        var c = (int)n;
        // ok: poi-csharp-sink-reflection--csharp-pointer
        int s2 = sizeof(int);
        // ok: poi-csharp-sink-reflection--csharp-pointer
        var k = (Foo)f;
        // ok: poi-csharp-sink-reflection--csharp-pointer
        var t = n-->0;
        // ok: poi-csharp-sink-reflection--csharp-pointer
        var u = "a->b";
    }

    // ruleid: poi-csharp-sink-reflection--csharp-pointer
    Pt* Get() => null;
    // ok: poi-csharp-sink-reflection--csharp-pointer
    int Plain() => 1;
}

// constructs.tsv's types the earlier forms missed (review round 3 cause E; adversarial a9-ptr.cs):
// a pointer array type, a function-pointer type as a parameter's and a return type, `fixed` with
// two or three declarators and with a statement for its body
// ruleid: poi-csharp-sink-reflection--csharp-unsafe
unsafe class F7
{
    // ruleid: poi-csharp-sink-reflection--csharp-pointer
    int*[] arr = new int*[3];
    // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
    static void Take(delegate*<int, void> f) { }
    // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
    static delegate*<int> Ret() => null;
    // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
    static delegate* unmanaged[Cdecl]<int, int> Ret2() { return null; }
    // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
    static void Arr(delegate*<int>[] fa) { }
    // ok: poi-csharp-sink-reflection--csharp-function__pointer
    static int Plain(int x, Func<int, int> g) => 0;
    // delegate*<int> Fake(int x) { }
    // ok: poi-csharp-sink-reflection--csharp-function__pointer
    static int Fake(int x) => 0;

    void M(byte[] a, byte[] b, string str)
    {
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        int*[] la = null;
        // ruleid: poi-csharp-sink-reflection--csharp-pointer
        int**[] lb;
        // ruleid: poi-csharp-sink-reflection--csharp-fixed, poi-csharp-sink-reflection--csharp-pointer
        fixed (byte* p1 = a, p2 = &a[1]) { }
        // ruleid: poi-csharp-sink-reflection--csharp-fixed, poi-csharp-sink-reflection--csharp-pointer
        fixed (byte* q1 = a, q2 = b, q3 = a) { }
        // ruleid: poi-csharp-sink-reflection--csharp-fixed, poi-csharp-sink-reflection--csharp-pointer
        fixed (char* c = str) Use(c);
        // ruleid: poi-csharp-sink-reflection--csharp-fixed, poi-csharp-sink-reflection--csharp-pointer
        fixed (char* c2 = str)
            Use(c2);
        // ruleid: poi-csharp-sink-reflection--csharp-function__pointer
        void Local(delegate*<int> lf) { }
    }

    // ruleid: poi-csharp-sink-reflection--csharp-pointer
    void Use(char* c) { }
}
