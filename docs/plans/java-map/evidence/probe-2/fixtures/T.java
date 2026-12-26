package p;
import java.io.*;
import java.util.*;
import java.util.function.*;
import static java.lang.Math.max;
import org.missing.Lib;

public class T extends Thread {
    static class MyStream extends FileInputStream {
        MyStream(String n) throws IOException { super(n); }
    }
    void f(String cmd, Lib lib) throws Exception {
        Runtime.getRuntime().exec(cmd);
        new ProcessBuilder(cmd).start();
        File f = new File(cmd);
        FileInputStream in = new FileInputStream(f);
        in.read();
        in.readAllBytes();
        MyStream ms = new MyStream(cmd);
        ms.read();
        ms.transferTo(System.out);
        System.out.println(max(1, 2));
        Function<String, File> mk = File::new;
        Predicate<File> ex = File::exists;
        List<String> l = new ArrayList<>();
        l.add("x");
        ArrayList<String> al = new ArrayList<>();
        al.add("x");
        start();
        lib.doIt(new File("y"));
        lib.x.run();
        Object o = lib.make();
        o.toString();
        this.equals(o);
        Runnable r = new Runnable() { public void run() {} };
        java.awt.Point p = new java.awt.Point();
        p.x = 3; p.y++; int z = p.x;
        Thread.State s = Thread.State.NEW;
    }
}
