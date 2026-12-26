package p;

import java.io.*;
import java.nio.file.Files;
import java.util.*;
import java.util.function.*;
import static java.lang.Math.max;

public class T extends Thread {
    static class MyStream extends FileInputStream {
        MyStream(String n) throws IOException { super(n); }
    }

    @Deprecated
    void f(String cmd, int[] arr) throws Exception {
        Runtime.getRuntime().exec(cmd);
        new ProcessBuilder(cmd).start();
        File f = new File(cmd);
        FileInputStream fis = new FileInputStream(f);
        fis.read();
        fis.mark(1);
        MyStream ms = new MyStream(cmd);
        ms.transferTo(System.out);
        System.out.println(max(1, 2));
        Function<String, File> mk = File::new;
        Predicate<java.nio.file.Path> ex = Files::exists;
        List<String> l = new ArrayList<>();
        l.add("x");
        start();
        this.equals(l);
        Runnable r = new Runnable() { public void run() {} };
        java.awt.Point p = new java.awt.Point();
        p.x = 3; p.y++; int z = p.x;
        Thread.State s = Thread.State.NEW;
        int big = Integer.MAX_VALUE;
        int n = arr.length;
        int[] copy = arr.clone();
        var sb = new StringBuilder();
        sb.append(cmd);
        l.forEach(x -> x.trim());
    }
}
