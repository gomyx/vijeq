# vijeq examples

Worked examples for vijeq: each one shows a small input with a rgb clamp problem and the exact report it produces.

## Example 1

```
$ vijeq sample1.txt
vijeq: color 1: fix (rgb clamp)
```

Exit status: 1.

## Example 2

```
$ vijeq sample2.txt
vijeq: color 2: warn (rgb clamp)
```

Exit status: 1.

## Example 3

```
$ vijeq sample3.txt
vijeq: color 3: ok (rgb clamp)
```

Exit status: 0.

