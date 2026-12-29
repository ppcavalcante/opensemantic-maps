// csharp-map slice 5, S45 (C48, C55, C93): every point of one action gives one key
using System.Diagnostics;
using System.IO;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

[Authorize]
public class Ctl : ControllerBase
{
    [Authorize]
    [HttpGet("x")]
    [Obsolete("Use Get(int)")]
    public IActionResult Get([FromQuery] string q)
    {
        File.ReadAllText(q);
        void Run() { Process.Start(q); }
        Run();
        return Ok();
    }
}

public class Outer
{
    [Authorize]
    public class Ctl : ControllerBase
    {
        [Authorize]
        public IActionResult Get([FromQuery] string q)
        {
            File.ReadAllText(q);
            void Run() { Process.Start(q); }
            Run();
            return Ok();
        }
    }
}
