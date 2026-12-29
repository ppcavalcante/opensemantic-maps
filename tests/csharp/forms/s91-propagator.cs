// csharp-map slice 2, S91 (C49 (d), C91): a user-defined operator written as an operator gives no
// point: the rule spells its metadata name, which C# source never calls. A scan target only:
// with no `ruleid` line it is no rule fixture.
class Operators
{
    void M(decimal a, decimal b)
    {
        // ok: poi-csharp-propagator-format--System-Decimal-op_Addition
        var c = a + b;  // L201
        // ok: poi-csharp-propagator-format--System-Decimal-op_Addition
        var d = decimal.Add(a, b);
    }
}
