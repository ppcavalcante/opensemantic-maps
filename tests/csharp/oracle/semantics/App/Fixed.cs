// S35 (C63): a fixed value's read is no site, by the surface's own predicate
public static class Fixed
{
    public static decimal M()
    {
        var x = decimal.One;
        var y = decimal.Parse("1");
        return x + y;
    }
}
