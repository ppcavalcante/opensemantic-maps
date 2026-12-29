// S34 (C24): an inherited or overriding member is credited to the pack member; a `new` one is not
using System.Data;
using System.Data.Common;
using System.IO;

public class SqlCommand : DbCommand
{
    public override string CommandText { get; set; }
    public override int CommandTimeout { get; set; }
    public override CommandType CommandType { get; set; }
    public override bool DesignTimeVisible { get; set; }
    public override UpdateRowSource UpdatedRowSource { get; set; }
    protected override DbConnection DbConnection { get; set; }
    protected override DbParameterCollection DbParameterCollection => null;
    protected override DbTransaction DbTransaction { get; set; }
    public override void Cancel() { }
    public override int ExecuteNonQuery() => 0;
    public override object ExecuteScalar() => null;
    public override void Prepare() { }
    protected override DbParameter CreateDbParameter() => null;
    protected override DbDataReader ExecuteDbDataReader(CommandBehavior behavior) => null;
}

public class Hider : MemoryStream
{
    public new int ReadByte() => 0;
}

public static class Uses2
{
    public static void M(SqlCommand c, Hider h)
    {
        c.ExecuteReader();
        c.Cancel();
        h.ReadByte();
        h.Flush();
    }
}
